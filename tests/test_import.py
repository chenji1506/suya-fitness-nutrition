from pathlib import Path
import sys, tempfile, unittest, io, subprocess, os, json, shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from reports import recover,session,stage,move,metric,records,Block,compare
from extract_report import extract
from composition import calc
import archive
from query import query

class Reports(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.h=Path(d.name)
        archive.initialize(self.h,True)
        self.r=self.h/'user-health'
        cm=session(self.r,'self',True)
        self.s=cm.__enter__()
        self.addCleanup(cm.__exit__,None,None,None)
    def add(self,text='体脂率 21.4%',day='2021-03-01'):
        return stage(self.s,text.encode(),'.txt',day)
    def change(self,r,action='confirm'):
        return move(self.s,action,r['id'],r['token'])
    def test_missing(self):
        with self.assertRaises(Block):metric(self.s,'bodyfat')
    def test_approval(self):
        r=self.add()
        self.assertFalse(list(records(self.s)))
        with self.assertRaises(Block):move(self.s,'confirm',r['id'],'invalid')
        self.change(r)
        self.assertEqual(metric(self.s,'bodyfat')['value'],21.4)
        with self.assertRaises(Block):self.add()
    def test_metadata(self):
        r=self.add()
        (self.s/'pending'/r['id']/'source').write_bytes(b'x')
        with self.assertRaises(Block):self.change(r)
    def test_undo(self):
        r=self.add()
        self.change(r)
        self.change(r,'undo')
        self.assertFalse(list(records(self.s)))
        self.change(r,'restore')
        self.assertEqual(metric(self.s,'bodyfat')['unit'],'%')
    def test_member(self):
        r=self.add()
        self.change(r)
        self.assertFalse(list(records(self.s.parent/'other')))
        with self.assertRaises(Block):
            with session(self.r,'../self',True):pass
    def test_manual(self):
        r=self.add('体脂率 18.2%\n腰围 80 cm\n臀围 90 cm\n骨骼肌 31 kg')
        self.assertEqual(len(r['rows']),4)
    def test_recover(self):
        r=self.add()
        self.change(r)
        shutil.rmtree(self.s/'confirmed'/r['id'])
        self.assertEqual(recover(self.s,r['id'],r['token'])['status'],'pending')
        self.change(r)
        self.assertEqual(metric(self.s,'bodyfat')['value'],21.4)
    def test_partial(self):
        from unittest.mock import patch
        result=extract(b'PBF 23%','.txt')
        result['pages'].append(dict(page=2,method='ocr_failed',empty=True))
        with patch('reports.extract',return_value=result):
            rec=self.add()
        with self.assertRaises(Block):self.change(rec)
        move(self.s,'confirm',rec['id'],rec['token'],True)
    def test_exclusions(self):
        self.assertEqual(len(extract('理想体重 60kg\nBMI 18-25'.encode(),'.txt')['rows']),0)
    def test_reject(self):
        r=self.add()
        self.change(r,'reject')
        self.assertFalse(list(records(self.s)))
    def test_conflict(self):
        self.change(self.add())
        r=self.add('体脂率 30%')
        self.assertEqual(r['conflicts'],['bodyfat'])
        with self.assertRaises(Block):self.change(r)
    def test_legacy(self):
        with (self.r/'health-records/measurements.csv').open('a') as f:
            f.write('2021-03-01,bodyfat,24,%,scale,example,current,\n')
        self.assertEqual(metric(self.s,'bodyfat')['value'],24)
        with self.assertRaises(Block):self.change(self.add())
    def test_trend(self):
        a=self.add()
        self.change(a)
        b=self.add('PBF 20.4%','2021-04-01')
        self.change(b)
        self.assertEqual(metric(self.s,'bodyfat','trend')['delta'],-1)
        self.assertEqual(compare(a,b)['changes'][0]['delta'],-1)
    def test_units(self):
        self.change(self.add('TC 5 mmol/L'))
        self.change(self.add('TC 150 mg/dL','2021-03-02'))
        with self.assertRaises(Block):metric(self.s,'TC','trend')
    def test_empty(self):
        r=self.add('体脂率 18\nLDL 1.1')
        self.assertFalse(r['rows'])
        with self.assertRaises(Block):self.change(r)
    def test_high(self):
        with self.assertRaises(Block):self.change(self.add('体脂率 125%'))
    def test_multiple_subjects(self):
        with self.assertRaises(Block):self.add('姓名：A\n姓名：B\nPBF 20%')
    def test_csv(self):
        rows=extract('指标,数值,单位\n体脂率,23,%\n肌酐,80,μmol/L'.encode(),'.csv')['rows']
        self.assertEqual(len(rows),2)
    def test_label(self):
        r=self.add('2021年3月1日\nLDL-C 2.1 mmol/L 1.2-3.4\n血压 120/80 mmHg\n影像所见：示例')
        self.assertEqual(r['rows'][0]['reference'],'1.2-3.4')
        self.assertEqual(len(r['rows']),4)
        self.assertIn('2021-03-01',r['dates'])
    def test_selection(self):
        r=stage(self.s,b'PBF 21%\nPBF 22%','.txt','2021-03-01',select='2')
        self.change(r)
        self.assertEqual(metric(self.s,'bodyfat')['value'],22)
    def test_provided(self):
        x=calc(80,180,percent=25,waist=80,hip=100)
        self.assertEqual((x['fat_kg'],x['fat_free_kg'],x['waist_hip_ratio']),(20,60,.8))
    def test_estimate(self):
        self.assertEqual(calc(81,180,age=40,sex='male')['bodyfat_pct'],23)
        with self.assertRaises(ValueError):calc(81,180,age=12,sex='male')
    def test_xlsx(self):
        try:import openpyxl
        except ImportError:self.skipTest('openpyxl')
        book=openpyxl.Workbook()
        book.active.append(['体脂率',19.5,'%'])
        stream=io.BytesIO()
        book.save(stream)
        self.assertEqual(extract(stream.getvalue(),'.xlsx')['rows'][0]['value'],19.5)
    def test_pdf(self):
        if not shutil.which('pdftotext') or not shutil.which('pdfinfo'):self.skipTest('poppler')
        try:from reportlab.pdfgen.canvas import Canvas
        except ImportError:self.skipTest('reportlab')
        f=io.BytesIO()
        pdf=Canvas(f)
        pdf.drawString(40,480,'PBF 21.3 %')
        pdf.save()
        self.assertEqual(extract(f.getvalue(),'.pdf')['rows'][0]['value'],21.3)
    def test_ocr(self):
        if not shutil.which('tesseract') or 'eng' not in subprocess.getoutput('tesseract --list-langs').split():self.skipTest('eng')
        try:from PIL import Image,ImageDraw,ImageFont
        except ImportError:self.skipTest('pillow')
        try:font=ImageFont.truetype('DejaVuSans.ttf',54)
        except OSError:self.skipTest('font')
        im=Image.new('RGB',(1000,200),'white')
        ImageDraw.Draw(im).text((55,55),'Body Fat 23.5 %',fill='black',font=font)
        for fmt in ['PNG','JPEG','PDF']:
            if fmt=='PDF' and not all(shutil.which(x) for x in ('pdftoppm','pdftotext','pdfinfo')):continue
            out=io.BytesIO()
            im.save(out,format=fmt)
            self.assertEqual(extract(out.getvalue(),'.'+fmt.lower(),'eng')['rows'][0]['value'],23.5)
