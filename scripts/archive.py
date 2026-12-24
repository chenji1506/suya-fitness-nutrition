"""Check an archive or explicitly initialize a new one. Linux only."""
import argparse, ctypes, fcntl, json, os, shutil, sys, tempfile
from pathlib import Path
import yaml
from manage import P,M,L,B,S,check,dump,pack,table

HEADERS={
 M:'date metric value unit method source status notes',
 B:'date time systolic_mmhg diastolic_mmhg pulse_bpm source',
 L:'date test_name short_name value unit reference_low reference_high flag lab source notes'
}

def inspect(root):
    root=root.resolve(strict=True)
    fd=os.open(root,os.O_DIRECTORY)
    try:
        fcntl.flock(fd,fcntl.LOCK_SH)
        check(not (root/'.suya-history/pending').exists(),'pending')
        for k in [P,M,L,B,S]:
            f=root/k
            check(f.resolve(strict=True)==f and f.is_file() and f.stat().st_nlink==1 and f.stat().st_uid==os.geteuid(),'unsafe')
            if k in HEADERS:
                table(f.read_bytes(),HEADERS[k])
        doc=yaml.safe_load((root/P).read_bytes())
        p=doc['profile']
        check(isinstance(p['basic'],dict) and isinstance(p['current_body'],dict),'schema')
        check(isinstance(yaml.safe_load((root/S).read_bytes()),dict),'history')
        return dict(ok=True,status='existing',empty_body=not p['current_body'],linked=False)
    finally:
        os.close(fd)

def initialize(home,apply=False):
    root=home/'user-health'
    check(home.is_dir() and not os.path.lexists(root),'exists')
    if not apply:return dict(ok=True,status='preview')
    stage=Path(tempfile.mkdtemp(dir=home,prefix='.health-init-'))
    try:
        for sub in ('health-records','nutrition','fitness','documents','reports'):
            (stage/sub).mkdir(mode=0o700)
        files={k:pack(h.split(),[]) for k,h in HEADERS.items()}
        files[P]=dump(dict(schema='community-1',profile=dict(basic={},current_body={},supplements=[])))
        files[S]=dump(dict(supplements=[],medications=[],conditions=[]))
        for k,v in files.items():
            with os.fdopen(os.open(stage/k,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as fp:
                fp.write(v)
        inspect(stage)
        rename=ctypes.CDLL(None,use_errno=True).renameat2
        if rename(-100,os.fsencode(stage),-100,os.fsencode(root),1)!=0:
            raise OSError(ctypes.get_errno(),'rename failed')
        return dict(ok=True,status='created')
    finally:
        if stage.exists():shutil.rmtree(stage)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['check','init'])
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    home=Path(os.environ.get('HERMES_HOME') or Path.home()/'.hermes')
    try:
        check(home.is_absolute() and home.is_dir(),'home')
        root=home/'user-health'
        if args.action=='init': result=initialize(home,args.apply)
        elif not os.path.lexists(root):result=dict(ok=True,status='absent')
        else:
            result=inspect(root)
            result['linked']=root.is_symlink()
        print(json.dumps(result))
    except Exception as e:
        print(json.dumps(dict(ok=False,status='blocked',error=type(e).__name__)))
        return 2

if __name__=='__main__':sys.exit(main())
