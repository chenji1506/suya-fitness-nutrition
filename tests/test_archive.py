from pathlib import Path
import tempfile, unittest, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import archive as ar
from manage import run,query,P

class Archive(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home=Path(d.name)
        self.r=self.home/'user-health'
        self.data=dict(date='2020-01-01',kg=81,cm=180)
    def test_preview(self):
        ar.initialize(self.home)
        self.assertFalse(self.r.exists())
    def test_existing(self):
        self.r.mkdir()
        with self.assertRaises(ValueError):ar.initialize(self.home,True)
    def test_dangling(self):
        self.r.symlink_to(self.home/'missing')
        with self.assertRaises(ValueError):ar.initialize(self.home,True)
    def test_empty(self):
        ar.initialize(self.home,True)
        self.assertTrue(ar.inspect(self.r)['empty_body'])
        self.assertEqual((self.r/P).stat().st_mode & 0o777,0o600)
    def test_link(self):
        ar.initialize(self.home,True)
        self.r.rename(self.home/'vault')
        self.r.symlink_to(self.home/'vault')
        self.assertTrue(ar.inspect(self.r)['empty_body'])
    def test_baseline(self):
        ar.initialize(self.home,True)
        a=run(self.home,'baseline',self.data,True)
        self.assertEqual(query('body',self.r)['data']['bmi_calculated'],25)
        with self.assertRaises(ValueError):run(self.home,'baseline',self.data,True)
        run(self.home,'undo',dict(id=a['backup']),True)
        self.assertTrue(ar.inspect(self.r)['empty_body'])
    def test_product(self):
        ar.initialize(self.home,True)
        data=dict(date='2020-01-01',name='Example pack B',grams_per_sachet=3)
        run(self.home,'register',data,True)
        with self.assertRaises(ValueError):run(self.home,'register',data,True)
        data.update(date='2020-01-02',sachets=2)
        run(self.home,'supplement',data,True)
        self.assertEqual(query('supplements',self.r)['data']['items'][0]['daily_powder_intake_g'],6)
        data.update(date='2020-01-03',grams_per_sachet=4)
        with self.assertRaises(ValueError):run(self.home,'supplement',data,True)
    def test_pending(self):
        ar.initialize(self.home,True)
        (self.r/'.suya-history').mkdir()
        (self.r/'.suya-history/pending').touch()
        with self.assertRaises(ValueError):ar.inspect(self.r)
