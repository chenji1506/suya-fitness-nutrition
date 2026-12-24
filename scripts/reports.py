"""Local private report ledger. Staged copies, explicit confirmation and reversible changes."""
import argparse, csv, fcntl, hashlib, json, math, os, re, shutil, sys, tempfile
from pathlib import Path
from contextlib import contextmanager
from manage import day, atomic
from extract_report import extract, FIELDS

class Block(Exception): pass

def require(ok,why):
    if not ok:raise Block(why)

def digest(b):return hashlib.sha256(b).hexdigest()
def encode(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()

def safe(d):
    require(not d.is_symlink() and d.is_dir() and d.stat().st_uid==os.geteuid() and not d.stat().st_mode & 0o077,'unsafe_private_directory')

@contextmanager
def session(root,member,write=False):
    require(re.fullmatch('[a-z][a-z0-9_-]{0,31}',member),'invalid_member')
    root=root.resolve(strict=True)
    fd=os.open(root,os.O_DIRECTORY)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        require(not (root/'.suya-history/pending').exists(),'previous_transaction_incomplete')
        base=root/'imports-v3'
        for d in [base,base/member]:
            if write:d.mkdir(mode=0o700,exist_ok=True)
            if os.path.lexists(d):safe(d)
        store=base/member
        for name in ('pending','confirmed','rejected','withdrawn','backups'):
            d=store/name
            if write:d.mkdir(mode=0o700,exist_ok=True)
            if os.path.lexists(d):safe(d)
        yield store
    finally:os.close(fd)

def getdoc(d):
    safe(d)
    p=d/'record.json'
    require(p.is_file() and not p.is_symlink(),'invalid_record')
    rec=json.loads(p.read_bytes())
    require(rec['id']==d.name and rec['member']==d.parent.parent.name,'wrong_member')
    require(rec['token']==digest(encode({k:v for k,v in rec.items() if k!='token'})),'metadata_changed')
    return rec

def verify(d):
    rec=getdoc(d)
    f=d/'source'
    require(not f.is_symlink() and f.is_file() and digest(f.read_bytes())==rec['id'],'source_changed')
    return rec

def records(store):
    for d in sorted((store/'confirmed').glob('*')):
        yield getdoc(d)

def legacy(root,only=None):
    for fn,fields in [('measurements.csv',()),('lab-results.csv',()),('blood-pressure.csv',('systolic','diastolic'))]:
        if only=='bodyfat' and fn!='measurements.csv':continue
        path=root/'health-records'/fn
        if not path.exists():continue
        require(path.resolve()==path and path.is_file(),'unsafe_legacy_path')
        with path.open(encoding='utf-8-sig',newline='') as fp:
            for r in csv.DictReader(fp):
                if r.get('status') in ('invalid','rejected','estimated','unconfirmed'):continue
                for key in fields or [r.get('short_name') or r.get('metric')]:
                    if not key:continue
                    key={'body_fat':'bodyfat','body_fat_percent':'bodyfat','体脂率':'bodyfat','PBF':'bodyfat'}.get(key,key)
                    try:v=float(r[key+'_mmhg'] if fields else r['value'])
                    except (KeyError,TypeError,ValueError):continue
                    if not math.isfinite(v):continue
                    yield dict(key=key,value=v,unit='mmHg' if fields else r['unit'],date=r['date'],source=fn,method=r.get('method') or 'legacy')

def history(store,only=None):
    if store.name=='self':yield from legacy(store.parent.parent,only)
    for rec in records(store):
        for row in rec['rows']:
            yield dict(row,date=rec['date'],source=rec['id'],institution=rec['institution'],measurement=rec['measurement'])

def validate(rows):
    seen=set()
    for r in rows:
        k,v=r['key'],r['value']
        if k=='note':continue
        require(k not in seen,'multiple_values_select_one_per_metric')
        seen.add(k)
        require(math.isfinite(v) and v>=0,'invalid_value')
        if r['unit']=='%':require(v<=100,'percentage_out_of_range')
        if k in ('height','weight','waist','hip','neck','bodyfat','BMI'):
            require(v>0 and not r.get('qualifier'),'check_body_value')
    require(rows,'no_candidates')

def conflicts(store,rec):
    others={(r['date'],r['key']) for r in history(store)}
    return sorted({r['key'] for r in rec['rows'] if r['key']!='note' and (rec['date'],r['key']) in others})

def stage(store,data,ext,date,institution='',measurement='unspecified',lang='chi_sim+eng',force=False,select=None):
    require(0<len(data)<=40*1024*1024,'file_size')
    require(all(len(x)<=120 and x.isprintable() for x in (institution,measurement)),'invalid_source')
    ident=digest(data)
    require(not any(os.path.lexists(store/k/ident) for k in ('confirmed','withdrawn')),'duplicate_or_withdrawn')
    date=day(date)
    result=extract(data,ext,lang,force)
    require(len(result['subject_hints'])<=1,'multiple_names_review_source')
    if select:
        ids=[int(x) for x in select.split(',')]
        require(all(0<i<=len(result['rows']) for i in ids) and len(ids)==len(set(ids)),'invalid_selection')
        result['rows']=[result['rows'][i-1] for i in ids]
    rec=dict(result,id=ident,ext=ext,date=date,member=store.name,institution=institution,measurement=measurement)
    rec['token']=digest(encode(rec))
    dest=store/'pending'/ident
    if dest.exists():
        require(verify(dest)['token']==rec['token'],'different_pending_preview_reject_first')
    else:
        tmp=Path(tempfile.mkdtemp(dir=store))
        try:
            atomic(tmp/'source',data)
            atomic(tmp/'record.json',encode(rec))
            tmp.rename(dest)
        finally:
            if tmp.exists():shutil.rmtree(tmp)
    return dict(rec,conflicts=conflicts(store,rec),status='pending')

def move(store,action,ident,token,partial=False):
    require(re.fullmatch('[0-9a-f]{64}',ident),'invalid_id')
    old,new={'confirm':('pending','confirmed'),'reject':('pending','rejected'),
             'undo':('confirmed','withdrawn'),'restore':('withdrawn','confirmed')}[action]
    src=store/old/ident
    rec=verify(src)
    require(token==rec['token'],'preview_changed')
    if new=='confirmed':
        require(partial or not any(x['empty'] for x in rec['pages']),'unread_pages_require_explicit_partial_approval')
        validate(rec['rows'])
        require(not conflicts(store,rec),'same_day_overlap_review')
    dest=store/new/ident
    if action=='reject':
        dest=store/new/(ident+'-'+os.urandom(5).hex())
    require(not os.path.lexists(dest),'destination_exists')
    if action!='reject':
        backup=store/'backups'/ident
        if not backup.exists():
            tmp=Path(tempfile.mkdtemp(dir=store))
            try:
                for f in ('source','record.json'): atomic(tmp/f,(src/f).read_bytes())
                tmp.rename(backup)
            finally:
                if tmp.exists():shutil.rmtree(tmp)
        require(verify(backup)['token']==token,'backup_mismatch')
    src.rename(dest)
    if action!='reject':
        try:verify(dest)
        except Exception:
            dest.rename(src)
            raise
    return dict(status=new,id=ident,member=store.name)

def metric(store,key,mode='latest'):
    rows=sorted([r for r in history(store,key) if r['key']==key],key=lambda r:r['date'])
    require(rows,'no_matching_record')
    for r in rows:
        day(r['date'])
        if key=='bodyfat':require(r['unit']=='%' and 0<r['value']<=100,'invalid_bodyfat')
    if mode=='latest':
        latest=[r for r in rows if r['date']==rows[-1]['date']]
        require(len(latest)==1,'multiple_latest_values')
        return latest[0]
    if mode=='history':return rows
    require(len(rows)>=2 and len(set(r['date'] for r in rows))==len(rows),'need_distinct_dates')
    require(len(set(r['unit'] for r in rows))==1 and all(not r.get('qualifier') and type(r['value']) in (float,int) for r in rows),'not_comparable')
    return dict(first=rows[0],last=rows[-1],count=len(rows),delta=round(rows[-1]['value']-rows[0]['value'],5),
                unit='percentage_points' if rows[0]['unit']=='%' else rows[0]['unit'],check_measurement_methods=True)

def compare(a,b):
    old={r['key']:r for r in a['rows'] if r['key']!='note'}
    changes=[]
    for r in b['rows']:
        prev=old.get(r['key'])
        if not prev:continue
        ok=prev['unit']==r['unit'] and not prev.get('qualifier') and not r.get('qualifier')
        changes.append(dict(key=r['key'],before=prev,after=r,delta=round(r['value']-prev['value'],5) if ok else None))
    return dict(dates=[a['date'],b['date']],changes=changes,check_methods=True)

def recover(store,ident,token):
    require(re.fullmatch('[0-9a-f]{64}',ident),'invalid_id')
    require(not any(os.path.lexists(store/k/ident) for k in ('pending','withdrawn','confirmed')),'existing_record')
    src=store/'backups'/ident
    rec=verify(src)
    require(token==rec['token'],'preview_changed')
    tmp=Path(tempfile.mkdtemp(dir=store))
    try:
        for f in ('source','record.json'):atomic(tmp/f,(src/f).read_bytes())
        tmp.rename(store/'pending'/ident)
    finally:
        if tmp.exists():shutil.rmtree(tmp)
    return dict(status='pending',id=ident)

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    for name in ('stage','recover','confirm','reject','undo','restore','show','list','latest','history','trend','compare'):
        q=sub.add_parser(name)
        q.add_argument('--member',required=True)
        if name=='stage':
            q.add_argument('file',type=Path,help='use - for plain text on stdin')
            q.add_argument('--date',required=True)
            q.add_argument('--institution',default='')
            q.add_argument('--measurement',default='unspecified')
            q.add_argument('--lang',default='chi_sim+eng')
            q.add_argument('--ocr',action='store_true')
            q.add_argument('--select')
        elif name in ('latest','history','trend'): q.add_argument('key')
        elif name!='list':
            q.add_argument('id')
            if name=='compare':q.add_argument('other')
            elif name!='show':q.add_argument('--token',required=True)
            if name in ('confirm','restore'):q.add_argument('--accept-partial',action='store_true')
    a=p.parse_args()
    try:
        home=Path(os.environ.get('HERMES_HOME') or Path.home()/'.hermes')
        require(home.is_absolute(),'absolute_home_required')
        with session(home/'user-health',a.member,a.cmd in ('stage','recover','confirm','reject','undo','restore')) as s:
            def find(ident):
                require(re.fullmatch('[0-9a-f]{64}',ident),'invalid_id')
                for k in ('confirmed','pending','withdrawn','backups'):
                    if (s/k/ident).exists():return dict(verify(s/k/ident),status=k)
                raise Block('unavailable')
            if a.cmd=='stage':
                if str(a.file)=='-':
                    content,ext=sys.stdin.buffer.read(1048577),'.txt'
                    require(len(content)<=1048576,'stdin_too_large')
                    content=(a.date+'\n').encode()+content
                else:
                    require(not a.file.is_symlink() and a.file.is_file() and a.file.stat().st_size<=40*1024*1024,'file_invalid')
                    content,ext=a.file.read_bytes(),a.file.suffix.lower()
                data=stage(s,content,ext,a.date,a.institution,a.measurement,a.lang,a.ocr,a.select)
            elif a.cmd=='recover':data=recover(s,a.id,a.token)
            elif a.cmd=='show': data=find(a.id)
            elif a.cmd=='list':
                data=[dict(status=k,id=r['id'],date=r['date'],count=len(r['rows'])) for k in ('pending','confirmed','withdrawn') for r in map(getdoc,(s/k).glob('*'))]
            elif a.cmd=='compare':
                a1,a2=find(a.id),find(a.other)
                require(a1['status']==a2['status']=='confirmed','unconfirmed')
                data=compare(a1,a2)
            elif a.cmd in ('latest','history','trend'):data=metric(s,a.key,a.cmd)
            else:data=move(s,a.cmd,a.id,a.token,getattr(a,'accept_partial',False))
        print(json.dumps(dict(ok=True,data=data),ensure_ascii=False,allow_nan=False))
    except Exception as e:
        print(json.dumps(dict(ok=False,error=str(e) if isinstance(e,Block) else type(e).__name__)))
        return 2
if __name__=='__main__':sys.exit(main())
