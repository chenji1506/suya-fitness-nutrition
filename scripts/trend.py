import os,fcntl,sys,json
from manage import Path,check,table,number,M
try:
    root=(Path(os.environ.get('HERMES_HOME') or Path.home()/'.hermes')/'user-health').resolve(strict=True)
    fd=os.open(root,os.O_DIRECTORY)
    fcntl.flock(fd,fcntl.LOCK_SH)
    check(not (root/'.suya-history/pending').exists() and (root/M).resolve()==root/M,'路径或事务异常')
    _,rows=table((root/M).read_bytes(),'date metric unit value status')
    data={}
    for r in rows:
        if r['metric']=='weight' and r['status'] in ('current','historical','confirmed','measured','reported'):
            check(r['unit']=='kg' and r['date'] not in data,'单位或重复日期')
            data[r['date']]=number(float(r['value']))
    check(len(data)>=2,'样本不足')
    start,end=min(data),max(data)
    print(json.dumps(dict(ok=True,n=len(data),first=start,last=end,first_kg=data[start],last_kg=data[end],change_kg=round(data[end]-data[start],3))))
except Exception:
    print('{"ok":false,"reason":"check measurements, dates, units and sample size"}')
    sys.exit(2)
