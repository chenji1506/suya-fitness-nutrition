"""Offline candidate extraction. All values require human review."""
import csv
import io
import re

import subprocess
import tempfile
import unicodedata
import zipfile
from pathlib import Path

# key: expected units, matching labels (longest first).
FIELDS = {
 'bodyfat':('%','体脂肪率|体脂百分比|体脂率|身体脂肪率|body fat percentage|body fat|PBF|BFR|bodyfat'),
 'fat_mass':('kg','体脂肪量|脂肪量|fat mass'),
 'lean_mass':('kg','去脂体重|去脂肪量|fat free mass|lean mass'),
 'muscle':('kg','骨骼肌量|骨骼肌|skeletal muscle mass|SMM'),
 'water':('%','体水分率|水分率|身体水分|body water'),
 'visceral':('level','内脏脂肪等级|visceral fat level'),
 'height':('cm','身高|height'),'weight':('kg','体重|weight'),
 'waist':('cm','腰围|waist'),'hip':('cm','臀围|hip'),'neck':('cm','颈围|neck'),
 'BMI':('kg/m2','体重指数|身体质量指数|BMI'),
 'pulse':('bpm','脉搏|心率|pulse|heart rate'),
 'TSH':('mIU/L|uIU/mL','促甲状腺激素|TSH'),
 'TC':('mmol/L|mg/dL','总胆固醇|total cholesterol|TC'),
 'TG':('mmol/L|mg/dL','甘油三酯|triglycerides|TG'),
 'LDL-C':('mmol/L|mg/dL','低密度脂蛋白胆固醇|低密度脂蛋白|LDL-C|LDL'),
 'HDL-C':('mmol/L|mg/dL','高密度脂蛋白胆固醇|高密度脂蛋白|HDL-C|HDL'),
 'GLU':('mmol/L|mg/dL','空腹血糖|葡萄糖|FPG|GLU'),
 'HbA1c':('%|mmol/mol','糖化血红蛋白|HbA1c'),
 'ALT':('U/L','谷丙转氨酶|丙氨酸氨基转移酶|ALT'),
 'AST':('U/L','谷草转氨酶|天门冬氨酸氨基转移酶|AST'),
 'GGT':('U/L','谷氨酰转肽酶|GGT'),
 'TBIL':('μmol/L|mg/dL','总胆红素|TBIL'),
 'UA':('μmol/L|mg/dL','尿酸|UA'),
 'Cr':('μmol/L|mg/dL','肌酐|CREA|Cr'),
 'UREA':('mmol/L|mg/dL','尿素|UREA'),
 'WBC':('10^9/L','白细胞计数|WBC'),'RBC':('10^12/L','红细胞计数|RBC'),
 'PLT':('10^9/L','血小板计数|PLT'),'HGB':('g/L|g/dL','血红蛋白|HGB')
}
ALIASES={s.casefold():k for k,(_,labels) in FIELDS.items() for s in labels.split('|')}
LABEL=re.compile(r'(?<![A-Za-z])('+'|'.join(map(re.escape,sorted(ALIASES,key=len,reverse=True)))+r')(?![a-z])',re.I)
DATE=re.compile(r'(?<!\d)(20\d\d|19\d\d)[年./-](\d{1,2})[月./-](\d{1,2})')
NUMBER=r'\d+(?:\.\d+)?'
BP=re.compile(r'(?:血压|\bBP|blood pressure)\s*:?\s*(\d{2,3})\s*/\s*(\d{2,3})\s*mmHg',re.I)
UNIT=r'(?:10\^?\d{1,2}/L|[a-zμ]+/[a-z0-9]+|%|mmHg|kg|cm|bpm|level|级|次/分)'
VALUE=re.compile(r'^\s*[:=]?\s*(?:[(]('+UNIT+r')[)])?\s*[:=]?\s*([<>≤≥]?)\s*('+NUMBER+r')(?![.\d])\s*([↑↓HL]?)\s*('+UNIT+r')?',re.I)

def clean(x):
    return unicodedata.normalize('NFKC',x).replace('×10','10').replace('µ','μ')

def parse(pages):
    rows=[]; dates=set(); missed=[]; subjects=set()
    for page,method,content in pages:
        for line_no,raw in enumerate(content.splitlines(),1):
            raw=raw.strip()
            if not raw: continue
            if len(raw)>2400: raise ValueError('oversized line')
            s=re.sub(r'(?<=[一-龥])\s+(?=[一-龥])','',clean(raw))
            for y,m,d in DATE.findall(s):
                dates.add(f'{y}-{int(m):02}-{int(d):02}')
            person=re.search(r'(?:姓名|Patient Name)\s*[:：]\s*([^\s,:，]{1,30})',clean(raw),re.I)
            if person: subjects.add(person[1])
            def add(key,value,unit,**extra):
                rows.append(dict(key=key,value=value,unit=unit,page=page,line=line_no,method=method,**extra))
            bp=BP.search(s)
            if bp:
                add('systolic',int(bp[1]),'mmHg');add('diastolic',int(bp[2]),'mmHg')
            if '血压' in s and not bp: missed.append([page,line_no])
            note=re.match(r'^(影像所见|影像诊断|检查所见|超声提示|检查结论|体检结论|医生建议|复查建议|尿蛋白|尿潜血|尿糖)\s*[:：]\s*(.+)',s)
            if note:
                add('note',note[1]+': '+note[2],'text')
                continue
            if re.search(r'理想体重|标准体重|目标体重|理想体脂|ideal weight|target weight',s,re.I):
                missed.append([page,line_no]);continue
            hits=list(LABEL.finditer(s))
            for i,match in enumerate(hits):
                key=ALIASES[match[0].casefold()]
                end=hits[i+1].start() if i+1<len(hits) else len(s)
                part=s[match.end():end]
                part=re.sub(r'^测定(?:增高|降低)?','',part)
                v=VALUE.match(part)
                if not v or v[3].startswith('0') and len(v[3])>1 and '.' not in v[3]:
                    missed.append([page,line_no]);continue
                unit=v[5] or v[1] or ''
                if not unit and key in ('BMI','visceral'):unit=FIELDS[key][0]
                unit={'级':'level','次/分':'bpm'}.get(unit,unit)
                valid=next((u for u in FIELDS[key][0].split('|') if u.casefold()==unit.casefold()),None)
                if not valid or (v[5] and v[1] and v[5].lower()!=v[1].lower()):
                    missed.append([page,line_no]);continue
                rest=part[v.end():]
                if re.match(r'^\s*[-~至—]\s*\d',rest):
                    missed.append([page,line_no]);continue
                ref=re.search(r'(?:[<>≤≥]\s*'+NUMBER+'|'+NUMBER+r'\s*[-~至—]\s*'+NUMBER+')',rest)
                add(key,float(v[3]),valid,qualifier=v[2],flag=v[4] or ('↑' if '↑' in rest else '↓' if '↓' in rest else ''),
                    reference=ref[0] if ref else '',label=match[0])
    if len(rows)>3000:raise ValueError('too many rows')
    return dict(rows=rows,dates=sorted(dates),subject_hints=sorted(subjects),review_lines=missed,
                pages=[dict(page=n,method=m,empty=not bool(t.strip())) for n,m,t in pages])

def call(args):
    return subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=90).stdout.decode('utf8')

def ocr(path,lang):
    if not re.fullmatch(r'[A-Za-z_]+(?:[+][A-Za-z_]+)*',lang):raise ValueError('language')
    langs=call(['tesseract','--list-langs']).splitlines()
    if any(x not in langs for x in lang.split('+')): raise RuntimeError('missing OCR language')
    return call(['tesseract',str(path),'stdout','-l',lang,'--psm','6'])

def extract(data,ext,lang='chi_sim+eng',force=False):
    if ext in ('.csv','.txt'):
        text=data.decode('utf-8-sig')
        if ext=='.csv':
            text='\n'.join(' '.join(row) for row in csv.reader(io.StringIO(text)))
        pages=[(1,ext[1:],text)]
    elif ext=='.xlsx':
        import openpyxl
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(x.file_size for x in z.infolist())>40000000:raise ValueError('xlsx size')
        wb=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=True,keep_links=False)
        pages=[]
        try:
            for n,s in enumerate(wb,1):
                if n>40 or (s.max_column or 0)>256 or (s.max_row or 0)>20000:raise ValueError('sheet size')
                lines=[]
                for idx,row in enumerate(s.iter_rows()):
                    if idx>=20000 or len(row)>256:raise ValueError('row size')
                    def render(cell):
                        v=cell.value
                        if type(v) in (int,float) and re.fullmatch(r'0(?:[.]0+)?%',cell.number_format or ''):
                            return f'{v*100:.8g}%'
                        return str(v)
                    lines.append(' '.join(render(c) for c in row if c.value is not None))
                pages.append((n,'xlsx','\n'.join(lines)))
        finally:wb.close()
    else:
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/('document'+ext)
            path.write_bytes(data)
            if ext=='.pdf':
                info=call(['pdfinfo',str(path)])
                total=int(re.search(r'(?m)^Pages:\s+(\d+)',info)[1])
                if not 1<=total<=100:raise ValueError('page limit')
                pages=[]
                for n in range(1,total+1):
                    opts=['-f',str(n),'-l',str(n)]
                    text='' if force else call(['pdftotext','-layout',*opts,str(path),'-'])
                    method='pdf'
                    if force or len(text.strip())<5:
                        try:
                            call(['pdftoppm',*opts,'-scale-to','2600','-singlefile','-png',str(path),str(path.parent/'p')])
                            text=ocr(path.parent/'p.png',lang)
                            method='ocr'
                        except (RuntimeError,OSError,subprocess.SubprocessError):
                            if force:raise
                            method='ocr_failed'
                            text=''
                    pages.append((n,method,text))
            elif ext in ('.png','.jpg','.jpeg','.webp','.tiff','.tif'):
                pages=[(1,'ocr',ocr(path,lang))]
            else:raise ValueError('unsupported format')
    if not any(x[2].strip() for x in pages):
        raise ValueError('empty or OCR unavailable')
    return parse(pages)


if __name__=='__main__':
    import argparse,json,sys
    parser=argparse.ArgumentParser(description='Inspect locally without archiving')
    parser.add_argument('file',type=Path)
    parser.add_argument('--lang',default='chi_sim+eng')
    parser.add_argument('--ocr',action='store_true')
    parser.add_argument('--summary',action='store_true')
    args=parser.parse_args()
    try:
        f=args.file
        if f.is_symlink() or not f.is_file() or f.stat().st_size>40*1024*1024:raise ValueError('file')
        res=extract(f.read_bytes(),f.suffix.lower(),args.lang,args.ocr)
        missing=[x['page'] for x in res['pages'] if x['empty']]
        if args.summary:
            res=dict(pages=len(res['pages']),candidates=len(res['rows']),unread_pages=missing,unmatched_lines=len(res['review_lines']))
        print(json.dumps(dict(ok=True,data=res),ensure_ascii=False,allow_nan=False))
    except Exception as exc:
        print(json.dumps(dict(ok=False,error=type(exc).__name__)))
        sys.exit(2)
