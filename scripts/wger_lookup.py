"""wger public list client. Queries stay local; no private health data."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unicodedata
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

BASE = 'https://wger.de/api/v2/exerciseinfo/'
TTL = 7*86400


def allowed(url):
    u = urlsplit(url)
    return u.scheme == 'https' and u.netloc == 'wger.de' and u.path == urlsplit(BASE).path


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise ValueError('redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def get(url):
    if not allowed(url):
        raise ValueError('url')
    req = Request(url, headers={'User-Agent':'suya-fitness-nutrition/3.1.0','Accept':'application/json'})
    with build_opener(Redirect()).open(req, timeout=20) as r:
        raw = r.read(16*1024*1024+1)
        if len(raw)>16*1024*1024:
            raise ValueError('response too large')
        return json.loads(raw)


def names(row):
    translations = row.get('translations') or row.get('exercises') or []
    return list(dict.fromkeys(x.strip() for x in [row.get('name')]+[t.get('name') for t in translations]
                              if isinstance(x,str) and x.strip()))


def fetch():
    url=BASE+'?limit=200'
    seen=set()
    records={}
    count=None
    while url:
        if not allowed(url) or url in seen or len(seen)>=100:
            raise ValueError('invalid pagination')
        seen.add(url)
        page=get(url)
        if count is None:
            count=page.get('count')
        for row in page['results']:
            key=row['id']
            if type(key)!=int or key in records:
                raise ValueError('invalid id')
            records[key]=dict(id=key,names=names(row),**{k:row.get(k) for k in
                ('category','muscles','muscles_secondary','equipment','license','license_author')})
        url=urljoin(url,page['next']) if page.get('next') else None
    if not records or not any(x['names'] for x in records.values()) or (count is not None and count!=len(records)):
        raise ValueError('incomplete list')
    return list(records.values())


def cache_path():
    return Path.home()/'.cache/hermes-fitness/fitness-nutrition-v3.json'


def load(path, refresh=False, offline=False):
    old=None
    try:
        cached=json.loads(path.read_bytes())
        age=time.time()-cached['time']
        rows=cached['rows']
        if rows and isinstance(rows,list) and all(type(x['id'])==int and isinstance(x['names'],list) for x in rows):
            old=rows
    except (ValueError,OSError,KeyError,TypeError):
        pass
    if old and not refresh and 0<=age<TTL:
        return old
    if offline:
        if old:
            print('Using expired offline cache',file=sys.stderr)
            return old
        raise ValueError('offline cache unavailable')
    try:
        rows=fetch()
    except Exception:
        if refresh or not old:
            raise
        print('Refresh failed, using expired cache',file=sys.stderr)
        return old
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf8') as out:
            json.dump(dict(time=time.time(),rows=rows),out,ensure_ascii=False)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return rows


def detail(key,offline=False):
    if not offline:
        try:
            for r in get(BASE+'?'+urlencode({'id':key}))['results']:
                if r['id']==key:
                    return r
        except Exception:
            pass
    for r in load(cache_path(),offline=offline):
        if r['id']==key:
            return dict(r,summary_only=True)
    raise LookupError('id unavailable')


def normalize(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())


def search(rows,term,limit):
    q=normalize(term)
    if not q or not 1<=limit<=100:
        raise ValueError('query')
    hits=[]
    for r in rows:
        options=[]
        for label in r['names']:
            s=normalize(label)
            rank=0 if q==s else 1 if s.startswith(q) else 2 if q in s else 3 if all(t in s for t in q.split()) else 4
            if rank<4:
                options.append((rank,len(s),label))
        if options:
            rank,n,label=min(options)
            hits.append((rank,n,r['id'],label))
    return {'suggestions':[{'value':label,'data':{'id':i,'base_id':i,'name':label}}
                           for _,_,i,label in sorted(hits)[:limit]]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('search')
    s.add_argument('term')
    s.add_argument('--limit',type=int,default=10)
    d=sub.add_parser('detail')
    d.add_argument('exercise_id',type=int)
    for arg in (s,d):
        arg.add_argument('--offline',action='store_true')
    sub.add_parser('refresh')
    a=p.parse_args()
    try:
        if a.cmd=='refresh':
            result=dict(count=len(load(cache_path(),refresh=True)))
        elif a.cmd=='detail':
            result=detail(a.exercise_id,a.offline)
        else:
            result=search(load(cache_path(),offline=a.offline),a.term,a.limit)
        print(json.dumps(result,ensure_ascii=False))
    except Exception as error:
        print(json.dumps(dict(error=type(error).__name__,status=getattr(error,'code',None))),file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
