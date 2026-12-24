"""V1.4 archive. Linux. Preview first, explicit apply. No networking."""
from pathlib import Path
import datetime as dt, os, sys, io, json, csv, math, tempfile, hashlib, fcntl, argparse, re
from zoneinfo import ZoneInfo
import yaml
from query import query,P,M,L,B,S

def check(condition,msg):
    if not condition: raise ValueError(msg)

def day(s):
    d=dt.date.fromisoformat(str(s))
    check(str(d)==str(s) and d<=now(),'日期格式错误或晚于北京时间')
    return str(d)

def now():
    return dt.datetime.now(ZoneInfo('Asia/Shanghai')).date()

def number(x):
    check(type(x) in (int,float) and math.isfinite(x) and x>0,'需要正数')
    return x

def text(x):
    check(isinstance(x,str) and 0<len(x.strip())<=150 and x==x.strip() and x.isprintable() and x[0] not in '=+@-','无效文本')
    return x

def digest(b):
    return hashlib.sha256(b).hexdigest()

def atomic(path,b):
    fd,name=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as out:
            out.write(b)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name,path)
        fd=os.open(path.parent,os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)
    finally:
        if os.path.exists(name):os.unlink(name)

def table(b,fields):
    r=csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline=''))
    h=r.fieldnames
    check(h and len(h)==len(set(h)) and set(fields.split())<=set(h),'CSV 表头不兼容')
    rows=list(r)
    for x in rows:
        check(None not in x and None not in x.values(),'CSV 列错位')
        day(x['date'])
    return h,rows

def pack(h,rows):
    s=io.StringIO(newline='')
    w=csv.DictWriter(s,h)
    w.writeheader()
    w.writerows(rows)
    return s.getvalue().encode('utf-8-sig')

def dump(obj):
    return yaml.safe_dump(obj,allow_unicode=True,sort_keys=False).encode()

def prepare(root,cmd,a,old):
    new={}
    d=day(a['date'])
    src=text(a.get('source','本人自述'))
    def obj(k):
        return yaml.safe_load(old[k].decode('utf-8-sig'))
    if cmd=='baseline':
        doc=obj(P)
        p=doc['profile']
        h,rows=table(old[M],'date metric value unit method source status notes')
        check(doc.get('schema')=='community-1' and p['basic']=={} and p['current_body']=={} and not rows,'仅支持新建的空档案')
        height,v=number(a['cm']),number(a['kg'])
        check(0.1<height<400 and v<1000,'请核对单位')
        p['basic']['height_cm']=dict(value=height,as_of=d,source=src)
        p['current_body']['weight_kg']=dict(value=v,date=d,source=src)
        p['current_body']['bmi']=dict(value=round(v/(height/100)**2,2),date=d,unit='kg/m2',status='calculated')
        p['last_updated']=str(now())
        for k,n,u in [('height',height,'cm'),('weight',v,'kg')]:
            rows.append(dict(date=d,metric=k,value=n,unit=u,source=src,status='current',method='user_reported'))
        new[P],new[M]=dump(doc),pack(h,rows)
    elif cmd=='register':
        name=text(a['name'])
        grams=number(a['grams_per_sachet'])
        for k,key in [(P,'name_as_reported'),(S,'name')]:
            doc=obj(k)
            p=doc['profile'] if k==P else doc
            check(all(r[key].casefold()!=name.casefold() for r in p['supplements']),'已有同名产品')
            p['supplements'].append({key:name,'grams_per_sachet':grams,'start_date':None,'registered_on':d,'source':src,'status':'registered'})
            p['last_updated']=str(now())
            new[k]=dump(doc)
    elif cmd=='weight':
        v=number(a['kg'])
        check(v<1000,'请核对 kg 单位')
        current=query('body',root)['data']
        height=current['height']['value']
        h,rows=table(old[M],'date metric value unit method source status notes')
        check(not any(r['metric']=='weight' and r['date']==d for r in rows) and d!=current['weight']['date'],'该日已有体重，请人工核对')
        latest=d>current['weight']['date']
        if latest:
            doc=obj(P)
            p=doc['profile']
            for r in rows:
                if r['metric'] in ('weight','BMI') and r['status']=='current': r['status']='historical'
            bmi=round(v/(height/100)**2,2)
            p['current_body']['weight_kg']=dict(value=v,date=d,source=src)
            p['current_body']['bmi']=dict(value=bmi,unit='kg/m2',status='calculated',date=d,calculation=f'{v}/({height}/100)^2')
            p['last_updated']=str(now())
            new[P]=dump(doc)
            rows.append(dict(date=d,metric='BMI',value=bmi,unit='kg/m2',method='calculated',source='profile.yaml',status='calculated',notes=f'height={height} cm'))
        rows.append(dict(date=d,metric='weight',value=v,unit='kg',source=src,status='current' if latest else 'historical',method='user_reported'))
        new[M]=pack(h,rows)
    elif cmd=='bp':
        h,rows=table(old[B],'date time systolic_mmhg diastolic_mmhg pulse_bpm source')
        t=a['time']
        check(dt.datetime.strptime(t,'%H:%M').strftime('%H:%M')==t,'时间须 HH:MM')
        check(not any(r['date']==d and r['time'][:5]==t for r in rows),'该分钟已有血压')
        hi,lo=number(a['sys']),number(a['dia'])
        check(type(hi)==type(lo)==int and hi>lo,'血压字段顺序或格式异常')
        pulse=number(a['pulse']) if 'pulse' in a else ''
        rows.append(dict(date=d,time=t,systolic_mmhg=hi,diastolic_mmhg=lo,pulse_bpm=pulse,source=src))
        new[B]=pack(h,rows)
    elif cmd=='labs':
        h,rows=table(old[L],'date test_name short_name value unit reference_low reference_high flag lab source notes')
        check('source' in a and type(a['items'])==list and a['items'],'缺少报告来源或项目')
        for x in a['items']:
            check(set(x)<=set('test_name short_name value unit reference_low reference_high flag lab notes'.split()),'化验字段不匹配')
            key=text(x['short_name'])
            text(x['test_name'])
            text(x['unit'])
            check(type(x['value']) in (float,int) and math.isfinite(x['value']) and x['value']>=0,'仅支持非负数值化验')
            for k,v in x.items():
                if type(v) in (float,int): check(math.isfinite(v),'非有限数')
                else:text(v)
            check(not any(r['date']==d and r['short_name'].casefold()==key.casefold() for r in rows),'该日已有同名化验')
            rows.append(dict(x,date=d,source=src))
        new[L]=pack(h,rows)
    elif cmd=='supplement':
        name=text(a['name'])
        count=a['sachets']
        check(type(count)==int and count>=0,'袋数须非负整数')
        for k,key in [(P,'name_as_reported'),(S,'name')]:
            doc=obj(k)
            p=doc['profile'] if k==P else doc
            matches=[r for r in p['supplements'] if r[key]==name]
            check(len(matches)==1,'两个档案中均须唯一匹配已登记产品')
            r=matches[0]
            check(d>str(r.get('dose_as_of') or '') and d>=str(r.get('start_date') or '') and d>=str(r.get('registered_on') or ''),'日期未晚于上次记录，请人工核对')
            grams=number(a['grams_per_sachet'])

            check(number(r.get('grams_per_sachet',grams))==grams,'规格冲突')
            if r.get('daily_sachets_user_takes') and r.get('daily_powder_intake_g') is not None:
                check(math.isclose(number(r['daily_sachets_user_takes'])*grams,number(r['daily_powder_intake_g'])),'旧档案规格冲突')
            check(count<100000 and math.isfinite(count*grams),'数量异常')
            r['grams_per_sachet']=grams
            r.update(daily_sachets_user_takes=count,daily_powder_intake_g=count*grams,dose_as_of=d,dose_source=src,status='user_reported' if count else 'stopped')
            if k==S:
                r['daily_intake']=None
                if 'notes' in r:r.setdefault('prior_notes',r.pop('notes'))
            p['last_updated']=str(now())
            new[k]=dump(doc)
    return new

def run(home,cmd,a,apply=False):
    root=(home/'user-health').resolve(strict=True)
    def path(k):
        f=root/k
        check(k in (P,M,L,B,S) and f.resolve(strict=True)==f and f.is_file() and f.stat().st_uid==os.geteuid() and f.stat().st_nlink==1,'目标须为当前用户所有的普通文件')
        return f
    folder=root/'.suya-history'
    check(not folder.is_symlink(),'备份目录异常')
    lock=os.open(root,os.O_DIRECTORY)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX)
        pending=folder/'pending'
        check(not pending.exists(),'存在未完成事务，请检查 .suya-history/pending 和对应备份')
        if cmd=='undo':
            ident=a['id']
            check(re.fullmatch('[a-z0-9_]{8}',ident),'编号异常')
            base=folder/ident
            check(not base.is_symlink() and (base/'done').is_file(),'找不到完整备份')
            meta=json.loads((base/'manifest').read_text())
            old={k:path(k).read_bytes() for k in meta}
            new={k:(base/Path(k).name).read_bytes() for k in meta}
            for k in meta:
                check(digest(old[k])==meta[k]['after'] and digest(new[k])==meta[k]['before'],'后续数据已改变或备份异常，拒绝回滚')
        else:
            keys={'baseline':[P,M],'register':[P,S],'weight':[P,M],'labs':[L],'bp':[B],'supplement':[P,S]}[cmd]
            old={k:path(k).read_bytes() for k in keys}
            new=prepare(root,cmd,a,old)
        result=dict(ok=True,action=cmd,files=list(new),applied=False)
        if not apply:return result
        folder.mkdir(mode=0o700,exist_ok=True)
        check(folder.stat().st_uid==os.geteuid() and folder.stat().st_mode&0o077==0,'备份目录须本人所有且权限 700')
        b=folder/os.urandom(4).hex()
        b.mkdir(mode=0o700)
        for k in new:atomic(b/Path(k).name,old[k])
        atomic(b/'manifest',json.dumps({k:dict(before=digest(old[k]),after=digest(new[k])) for k in new}).encode())
        check(all(path(k).read_bytes()==v for k,v in old.items()),'文件已变化')
        atomic(pending,b.name.encode())
        changed=[]
        try:
            for k,v in new.items():
                changed.append(k)
                atomic(path(k),v)
                check(path(k).read_bytes()==v,'回读不一致')
            if cmd in ('baseline','weight'):query('body',root)
            atomic(b/'done',b'ok')
        except BaseException:
            for k in changed: atomic(path(k),old[k])
            pending.unlink()
            raise
        pending.unlink()
        return dict(result,applied=True,backup=b.name)
    finally:os.close(lock)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['baseline','register','weight','bp','labs','supplement','undo'])
    p.add_argument('--apply',action='store_true')
    opt=p.parse_args()
    try:
        data=json.load(sys.stdin)
        fields={'baseline':'date cm kg source','register':'date name grams_per_sachet source','weight':'date kg source','bp':'date time sys dia pulse source','labs':'date source items','supplement':'date name sachets grams_per_sachet source','undo':'id'}
        check(set(data)<=set(fields[opt.action].split()),'字段不匹配')
        print(json.dumps(run(Path(os.environ.get('HERMES_HOME') or Path.home()/'.hermes'),opt.action,data,opt.apply)))
    except Exception as ex:
        print(json.dumps(dict(ok=False,error=type(ex).__name__,reason=str(ex) if type(ex)==ValueError and str(ex)[:1].isascii()==False else '检查输入、档案及权限'),ensure_ascii=False))
        sys.exit(2)
