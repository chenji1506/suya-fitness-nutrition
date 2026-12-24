from pathlib import Path
import unittest,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from query import query,M,P
class ReadTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        (self.root/M).parent.mkdir()
        (self.root/P).write_text('profile: {basic: {height_cm: {value: 180, as_of: 2020-01-01}}, current_body: {weight_kg: {value: 81, date: 2020-01-01}}}')
        (self.root/M).write_text('date,metric,value,unit,status\n2019-02-02,weight,88,kg,historical\n',encoding='utf-8-sig')
    def test_body(self):
        self.assertEqual(query('bmi',self.root)['data']['bmi_calculated'],25)
    def test_missing(self):
        (self.root/P).unlink()
        with self.assertRaises(FileNotFoundError):query('weight',self.root)
    def test_conflict(self):
        with (self.root/M).open('a') as f:f.write('2020-01-01,weight,80,kg,current\n')
        with self.assertRaises(ValueError):query('weight',self.root)
    def test_newer(self):
        with (self.root/M).open('a') as f:f.write('2020-01-02,weight,80,kg,current\n')
        with self.assertRaises(ValueError):query('weight',self.root)
    def test_narrow(self):
        self.assertEqual(list(query('weight',self.root)['data']),['weight'])
    def test_link(self):
        (self.root/P).unlink()
        (self.root/P).symlink_to(Path(__file__).resolve())
        with self.assertRaises(ValueError):query('weight',self.root)
