"""Exact extrema deletion diagnostic; diagnostic only, never used to tune test intervals."""
from fractions import Fraction as F
import pandas as pd,numpy as np
from pathlib import Path
from transport import vertices,bounds
def run(root):
 v=vertices(root/'release/brazil_fit_audit.json')
 for name in ['direct','pvdb','solarmagix','solarmagix_guard']:
  p=root/'results'/name
  if not (p/'daily.csv').exists():continue
  g=bounds(pd.read_csv(p/'daily.csv'),v);result=[]
  for pair,c in g[g.split=='commission'].groupby('site'):
   c=c.sort_values('day').head(28)
   a=[F(str(y))-F(str(u)) for y,u in zip(c.y,c.hi)];b=[F(str(y))-F(str(l)) for y,l in zip(c.y,c.lo)]
   A=max(a);B=min(b);W=max(F(0),(A-B)/2);AA=sorted(a,reverse=True);BB=sorted(b)
   for i,t in enumerate(c.day):
    ap=AA[1] if a[i]==A and a.count(A)==1 else A;bp=BB[1] if b[i]==B and b.count(B)==1 else B
    w=max(F(0),(ap-bp)/2);brute=max(F(0),(max(a[:i]+a[i+1:])-min(b[:i]+b[i+1:]))/2)
    assert w==brute and 0<=w<=W
    result.append(dict(site=pair,day=t,baseline_dilation=float(W),deleted_dilation=float(w),reduction=float(W-w),unique_max=a[i]==A and a.count(A)==1,unique_min=b[i]==B and b.count(B)==1))
  d=pd.DataFrame(result);d.to_csv(p/'leave_one_out_certificate.csv',index=False);print(name,len(d),'max reduction',d.loc[d.reduction.idxmax()].to_dict())
if __name__=='__main__':
 import sys;run(Path(sys.argv[1]))
