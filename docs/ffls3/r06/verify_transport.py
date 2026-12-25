"""Independent certificate/ledger audit: exact rational and direct LP checks."""
import csv,json,sys,random
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
import numpy as np
from scipy.optimize import linprog

def read(p):return list(csv.DictReader(open(p,newline='')))
def check_folder(p):
 p=Path(p);audit=read(p/'commissioning_audit.csv');r=read(p/'ledger.csv');acc=defaultdict(lambda:[0,0,0,0,0.,0.,0.])
 for z in audit:
  A,B,s,w=map(float,[z['A'],z['B'],z['shift'],z['dilation']])
  assert w>=0 and abs(w-max(0,(A-B)/2))<1e-12 and A-w<=s+1e-12 and s<=B+w+1e-12
  assert z['cal_last']<z['test_first']
 for z in r:
  y,l,u,th=map(float,[z['y'],z['lo'],z['hi'],z['threshold']]);assert l<=u
  cover=l<=y<=u;dec='above' if l>th else 'below' if u<th else 'unresolved';wrong=dec=='above' and y<=th or dec=='below' and y>=th
  assert cover==(z['covered']=='True') and dec==z['decision'] and wrong==(z['wrong']=='True')
  a=acc[(z['k'],z['method'])];a[0]+=1;a[1]+=cover;a[2]+=dec!='unresolved';a[3]+=wrong
  a[4]+=u-l;a[5]+=u-l+20*max(0,l-y,y-u);a[6]+=abs(y-(l+u)/2)
 for z in read(p/'summary.csv'):
  a=acc[(z['k'],z['method'])];assert [int(float(z[k])) for k in ['n','covered','issued','wrong']]==a[:4]
  assert all(abs(float(z[k])-a[j]/a[0])<1e-10 for k,j in [('mean_width',4),('mean_interval_score',5),('center_MAE',6)])
 # Random certificates, independent direct LP using all inequalities.
 rng=random.Random(13105)
 for _ in range(300):
  L=[];U=[]
  for j in range(rng.randint(1,20)):
   c=F(rng.randint(-200,200),1000);v=F(rng.randint(0,100),1000);L.append(c);U.append(c+v)
  A=max(L);B=min(U);w=max(F(0),(A-B)/2);s=(A+B)/2 if A>B else min(max(F(0),A),B)
  assert all(x-w<=s<=z+w for x,z in zip(L,U))
  if w>0:assert A-(w-F(1,100000))>B+(w-F(1,100000))
  lp=linprog([0,1],A_ub=[[-1,-1],[1,-1]]*len(L),b_ub=[z for x,y in zip(L,U) for z in (-float(x),float(y))],bounds=[(None,None),(0,None)],method='highs')
  assert lp.success and abs(lp.fun-float(w))<1e-8
 result=dict(commissioning_certificates=len(audit),ledger_rows=len(r),summary_rows=len(acc),independent_random_LP_cases=300,status='PASS')
 (p/'independent_qa.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':check_folder(sys.argv[1])
