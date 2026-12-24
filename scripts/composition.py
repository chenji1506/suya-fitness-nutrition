"""Offline composition calculator. Never saves estimates."""
import argparse, json, math

def calc(kg,cm,percent=None,age=None,sex=None,waist=None,hip=None):
    if any(not math.isfinite(v) or v<=0 for v in (kg,cm,waist,hip) if v is not None):raise ValueError()
    bmi=kg/(cm/100)**2
    kind='provided'
    if percent is None:
        if age is None or not 18<=age<=83 or sex not in ('male','female'):raise ValueError()
        percent=1.2*bmi+0.23*age-10.8*(sex=='male')-5.4
        kind='estimated_PMid_2043597'
    if not 0<percent<100:raise ValueError()
    fat=kg*percent/100
    data=dict(bmi=round(bmi,2),bodyfat_pct=round(percent,2),basis=kind,fat_kg=round(fat,2),fat_free_kg=round(kg-fat,2))
    if waist:
        data['waist_height_ratio']=round(waist/cm,3)
        if hip:data['waist_hip_ratio']=round(waist/hip,3)
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('kg','cm','percent','waist','hip'):p.add_argument('--'+k,type=float,required=k in ('kg','cm'))
    p.add_argument('--sex',choices=['male','female'])
    p.add_argument('--age',type=int)
    try:print(json.dumps(calc(**vars(p.parse_args())),allow_nan=False))
    except (ValueError,OverflowError,ZeroDivisionError):p.error('check inputs; provide --percent or adult --age and --sex')
