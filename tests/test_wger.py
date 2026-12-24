import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import wger_lookup as w

class Client(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path=Path(t.name)/'cache'
        self.row=dict(id=10,translations=[dict(name='Box squat'),dict(name='箱式深蹲')])
        self.pages=[dict(count=2,next='?offset=1',results=[self.row]),
                    dict(count=2,next=None,results=[dict(id=20,name='Squat')])]
    def test_pagination(self):
        with patch.object(w,'get',side_effect=self.pages) as api:
            rows=w.fetch()
            self.assertEqual(api.call_count,2)
        self.assertEqual(w.search(rows,'squat',1)['suggestions'][0]['data']['id'],20)
        self.assertEqual(w.search(rows,'深蹲',5)['suggestions'][0]['data']['id'],10)
    def test_bad_next(self):
        self.pages[0]['next']='https://invalid.example/'
        with patch.object(w,'get',side_effect=self.pages), self.assertRaises(ValueError):
            w.fetch()
    def test_wrong_id(self):
        with patch.object(w,'get',return_value=self.pages[1]),patch.object(w,'load',return_value=[]),self.assertRaises(LookupError):
            w.detail(10)
    def test_detail(self):
        with patch.object(w,'get',return_value=self.pages[0]) as get:
            self.assertEqual(w.detail(10),self.row)
            get.assert_called_once_with(w.BASE+'?id=10')
    def test_cache(self):
        with patch.object(w,'get',side_effect=self.pages):
            data=w.load(self.path)
        with patch.object(w,'fetch') as api:
            self.assertEqual(w.load(self.path,offline=True),data)
            self.assertEqual(w.load(self.path),data)
            api.assert_not_called()
    def test_incomplete(self):
        with patch.object(w,'get',side_effect=self.pages):
            w.load(self.path)
        old=self.path.read_bytes()
        with patch.object(w,'get',return_value=self.pages[1]), self.assertRaises(ValueError):
            w.load(self.path,refresh=True)
        self.assertEqual(self.path.read_bytes(),old)
    def test_expired(self):
        with patch.object(w,'get',side_effect=self.pages),patch.object(w.time,'time',return_value=1):
            data=w.load(self.path)
        with patch.object(w,'fetch',side_effect=OSError()) as api, patch.object(w.sys,'stderr'):
            self.assertEqual(w.load(self.path),data)
            api.assert_called_once()
