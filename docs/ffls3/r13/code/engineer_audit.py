"""R13 independent exact rational CLI; CSV input, no dependencies. CC0."""
import argparse,csv,json,re
from pathlib import Path
from fractions import Fraction as F
from erir import relative_box,signed_residuals,solve,classify
H={"pv":['id','split','dc1','ac1','dc2','ac2'],"generic":['id','split','base_lower','base_upper','measurement_lower','measurement_upper']}
def dec(v):
    s=str(v).strip()
    if len(s)>48 or not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?',s):raise ValueError("finite decimal required")
    exp=int(s.lower().partition('e')[2] or '0')
    if abs(exp)>100:raise ValueError("decimal exponent too large")
    return F(s)
def audit(rows,mode='pv',budget=1,target='G',radius='0.5',threshold='95',cap='3',unit='units',vertices=None):
    if vertices is None:vertices=json.loads((Path(__file__).resolve().parent/'worked_examples_fixture.json').read_text())['vertices']
    if not 2<=len(rows)<=1000 or target not in ('G','P'):raise ValueError("invalid row count or target")
    V=[[F(v) for v in row] for row in vertices]
    f=100 if mode=='pv' else 1;delta=dec(radius)/100 if mode=='pv' else F(0)
    th=dec(threshold)/f if str(threshold).strip() else None;wc=dec(cap)/f if str(cap).strip() else None
    if not 0<=delta<1 or (wc is not None and wc<0) or (th is not None and wc is None):raise ValueError("invalid radius or cap")
    seen=set();cal=[];test=[];data=[]
    for row in rows:
        row=[str(x).strip() for x in row];id,split,*v=row
        if len(row)!=6 or not id or len(id)>100 or id in seen or split not in ('cal','test') or (split=='cal' and test):raise ValueError("invalid ID, split, or order")
        seen.add(id);a,b,c,d=map(dec,v);y=None
        if mode=='pv':
            if min(a,c)<=0:raise ValueError("DC must be positive")
            p=a/(a+c);y=(b+d)/(a+c);L=min(p*u+(1-p)*s for u,s in V);U=max(p*u+(1-p)*s for u,s in V);P,G=relative_box(a,b,c,d,delta,vertices)
        else:L,U=a,b;P,G=signed_residuals(a,b,c,d)
        (cal if split=='cal' else test).append((id,L,U,y,P,G));data.append(row)
    if not test or not 0<=budget<len(cal):raise ValueError("require calibration and test rows, with budget < calibration size")
    I=[x[5 if target=='G' else 4] for x in cal];fit=solve(I,budget);full=solve(I,0)
    def fm(m):return dict(shift=str(m[0]),dilation=str(m[1]),retained=m[2])
    def check(x,m):
        _,L,U,y,P,G=x;s,w,_=m;l=L+s-w;u=U+s+w;width=u-l;status=classify(P,G,s,w).capitalize()
        decision,reason='Not requested','No threshold specified.'
        if th is not None:
            if width>wc:decision,reason='Abstain','Repaired nominal envelope exceeds the width cap.'
            elif l>th:decision,reason='Above','Both nominal envelope endpoints strictly exceed the threshold.'
            elif u<th:decision,reason='Below','Both nominal envelope endpoints strictly fall below the threshold.'
            else:decision,reason='Abstain','Nominal envelope touches or straddles the threshold.'
        return dict(lower=str(l),upper=str(u),width=str(width),status=status,decision=decision,reason=reason,nominal_inside=None if y is None else l<=y<=u)
    tests=[dict(id=x[0],nominal=None if x[3] is None else str(x[3]),P=list(map(str,x[4])),G=list(map(str,x[5])),frozen=check(x,(F(0),F(0),0)),full=check(x,full),chosen=check(x,fit)) for x in test]
    return dict(version='R13',mode=mode,unit='percent / percentage points' if mode=='pv' else unit,target=target,budget=budget,radius=str(delta),threshold=None if th is None else str(th),cap=None if wc is None else str(wc),calibration=len(cal),test_count=len(test),fit=fm(fit),full=fm(full),tests=tests,headers=H[mode],inputs=data,vertices=vertices if mode=='pv' else None)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('csv');p.add_argument('--mode',choices=H,default='pv');p.add_argument('--budget',type=int,default=1);p.add_argument('--target',choices=['P','G'],default='G');p.add_argument('--radius',default='0.5');p.add_argument('--threshold',default='95');p.add_argument('--cap',default='3');p.add_argument('--unit',default='units');a=p.parse_args()
    with open(a.csv,encoding='utf-8-sig',newline='') as f:rows=[r for r in csv.reader(f) if any(s.strip() for s in r)]
    if [s.strip().lower() for s in rows[0]]!=H[a.mode]:raise ValueError('expected '+','.join(H[a.mode]))
    print(json.dumps(audit(rows[1:],a.mode,a.budget,a.target,a.radius,a.threshold,a.cap,a.unit),indent=2))
