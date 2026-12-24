"""Read only selected fields from a V1.4 archive."""
import os, json, sys, math, csv, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

P='profile.yaml'
M='health-records/measurements.csv'
L='health-records/lab-results.csv'
B='health-records/blood-pressure.csv'
S='health-records/medical-history.yaml'

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def query(action,root):
    import yaml
    today=datetime.datetime.now(ZoneInfo('Asia/Shanghai')).date()
    root=root.resolve(strict=True)
    files=[]
    def read(rel):
        f=(root/rel).resolve(strict=True)
        require(root in f.parents and f.is_file(),'文件路径异常')
        files.append(rel)
        return f.read_text(encoding='utf-8-sig')
    def rows(rel):
        return list(csv.DictReader(read(rel).splitlines(keepends=True),strict=True))
    def day(x):
        d=datetime.date.fromisoformat(str(x))
        require(d<=today,'记录日期在未来')
        return d.isoformat()
    def num(x):
        require(not isinstance(x,bool),'数值格式异常')
        v=float(x)
        require(math.isfinite(v) and v>0,'无效测量')
        return v
    def metric(k):
        field='height_cm' if k=='height' else 'weight_kg'
        unit='cm' if k=='height' else 'kg'
        obj=profile['basic' if k=='height' else 'current_body'][field]
        date=day(obj['as_of' if k=='height' else 'date'])
        value=num(obj['value'])
        for row in measures:
            if row['metric']!=k or row['status'] not in ('current','confirmed','measured','reported'):
                continue
            dt=day(row['date'])
            if dt>=date:
                require(dt==date and row['unit']==unit and num(row['value'])==value,'同日不一致或有更新测量，请核对档案')
        return dict(value=value,unit=unit,date=date,source=obj.get('source'))
    result={}
    if action=='bodyfat':
        from reports import session,metric,Block
        try:
            with session(root,'self') as store:
                result=metric(store,'bodyfat')
            files.append('health-records/measurements.csv' if result['source']=='measurements.csv' else 'imports-v3/self/confirmed')
        except Block as e:
            return dict(ok=False,error=str(e),files=[])
    elif action in ('body','height','weight','bmi'):
        profile=yaml.safe_load(read(P))['profile']
        measures=rows(M)
        for k in ('height','weight'):
            if action in ('body','bmi',k):
                result[k]=metric(k)
        if action in ('body','bmi'):
            result['bmi_calculated']=round(result['weight']['value']/(result['height']['value']/100)**2,2)
    elif action in ('lipids','bp'):
        labs=action=='lipids'
        data=rows(L if labs else B)
        if labs:
            data=[x for x in data if x['short_name'] in ('TC','TG','HDL-C','LDL-C')]
        require(data,'没有匹配记录')
        date=max(day(x['date']) for x in data)
        result['date']=date
        result['records']=[]
        fields=('short_name','value','unit','source') if labs else ('time','systolic_mmhg','diastolic_mmhg','source')
        for x in data:
            if x['date']==date:
                if labs:
                    num(x['value'])
                    require(x['unit'].strip(),'单位缺失')
                else:
                    num(x['systolic_mmhg'])
                    num(x['diastolic_mmhg'])
                result['records'].append({k:x[k] for k in fields})
        require(result['records'],'日期格式不一致')
    elif action=='supplements':
        data=yaml.safe_load(read(S))
        require(data.get('supplements'),'无补充剂记录')
        result['archive_updated']=data.get('last_updated')
        result['items']=[{k:x.get(k) for k in ('name','dose_as_of','grams_per_sachet','daily_sachets_user_takes','daily_powder_intake_g','active_plant_sterol_content_per_sachet_mg','status')} for x in data['supplements']]
    else:
        raise ValueError('未知查询')
    return dict(ok=True,files=files,data=result)

if __name__=='__main__':
    try:
        root=Path(os.getenv('HERMES_HOME') or Path.home()/'.hermes')/'user-health'
        import fcntl
        fd=os.open(root,os.O_DIRECTORY)
        fcntl.flock(fd,fcntl.LOCK_SH)
        require(not (root/".suya-history/pending").exists(),"pending")
        response=query(sys.argv[1],root)
        print(json.dumps(response,ensure_ascii=False,default=str,allow_nan=False))
        if not response['ok']:sys.exit(2)
    except Exception as e:
        print(json.dumps(dict(ok=False,error=type(e).__name__,message='请检查依赖、档案路径、权限、字段、日期及记录冲突。禁止用记忆补值。'),ensure_ascii=False))
        sys.exit(2)
