from pathlib import Path
import sys,tempfile,unittest,yaml,json,subprocess,os
from unittest.mock import patch
D=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(D))
import manage as m

class TestWrite(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.h=Path(t.name)
        self.r=self.h/'user-health'
        (self.r/'health-records').mkdir(parents=True)
        self.n='Example Pack'
        (self.r/m.P).write_bytes(m.dump(dict(profile=dict(basic=dict(height_cm=dict(value=180,as_of='2020-01-01')),current_body=dict(weight_kg=dict(value=80,date='2020-01-01')),supplements=[dict(name_as_reported=self.n)]))))
        (self.r/m.S).write_bytes(m.dump(dict(supplements=[dict(name=self.n)])))
        (self.r/m.M).write_text('date,metric,value,unit,method,source,status,notes\n2020-01-01,weight,80,kg,test,test,current,\n')
        (self.r/m.B).write_text('date,time,systolic_mmhg,diastolic_mmhg,pulse_bpm,source\n')
        (self.r/m.L).write_text('date,test_name,short_name,value,unit,reference_low,reference_high,flag,lab,source,notes\n')
    def weight(self,v=81,d='2020-01-02',apply=True):
        return m.run(self.h,'weight',dict(kg=v,date=d),apply)
    def test_preview(self):
        self.assertFalse(self.weight(apply=False)['applied'])
        self.assertFalse((self.r/'.suya-history').exists())
    def test_update_undo(self):
        before=(self.r/m.P).read_bytes()
        a=self.weight()
        self.assertEqual(m.query('body',self.r)['data']['bmi_calculated'],25)
        m.run(self.h,'undo',dict(id=a['backup']),True)
        self.assertEqual(before,(self.r/m.P).read_bytes())
    def test_conflict(self):
        a=self.weight()
        self.weight(82,'2020-01-03')
        with self.assertRaises(ValueError):m.run(self.h,'undo',dict(id=a['backup']),True)
    def test_trend(self):
        self.weight()
        out=subprocess.check_output([sys.executable,'-B',D/'trend.py'],env=dict(os.environ,HERMES_HOME=str(self.h)))
        self.assertEqual(json.loads(out)['change_kg'],1)
    def test_history(self):
        self.weight(60,'2019-01-01')
        self.assertEqual(m.query('weight',self.r)['data']['weight']['value'],80)
    def test_duplicate(self):
        self.weight()
        with self.assertRaises(ValueError):self.weight()
    def test_invalid(self):
        with self.assertRaises(ValueError):self.weight(-5)
    def test_bp(self):
        a=dict(date='2018-01-11',time='15:04',sys=123,dia=80)
        m.run(self.h,'bp',a,True)
        self.assertEqual(m.query('bp',self.r)['data']['records'][0]['systolic_mmhg'],'123')
        with self.assertRaises(ValueError):m.run(self.h,'bp',a,True)
    def test_labs(self):
        a=dict(date='2020-01-01',source='demo',items=[dict(short_name='TC',test_name='TC',unit='mmol/L',value=4)])
        m.run(self.h,'labs',a,True)
        self.assertEqual(m.query('lipids',self.r)['data']['date'],a['date'])
        with self.assertRaises(ValueError):m.run(self.h,'labs',a,True)
    def test_supp(self):
        m.run(self.h,'supplement',dict(date='2020-01-01',name=self.n,sachets=1,grams_per_sachet=2),True)
        self.assertEqual(m.query('supplements',self.r)['data']['items'][0]['daily_powder_intake_g'],2)
    def test_failure(self):
        orig=m.atomic
        def fail(p,b):
            if p==self.r/m.M and b!=p.read_bytes():raise IOError()
            orig(p,b)
        with patch.object(m,'atomic',fail):
            with self.assertRaises(IOError):self.weight()
        self.assertEqual(m.query('weight',self.r)['data']['weight']['value'],80)
