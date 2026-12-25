"""Independent Charnes-Cooper LP oracle for sharp ratio endpoints; geometry boundary tests."""
from fractions import Fraction as F
from scipy.optimize import linprog
import numpy as np,json
from nist_poly import regions,limits,oracle
from pathlib import Path
def ratio(reg, n, den, delta=F(1,1000000)):
 v=[p for _,poly,_ in reg for p in poly]
 if not v or min(den[0]*u+den[1]*s+den[2] for u,s in v)<delta:return None
 y=[(n[0]*u+n[1]*s+n[2])/(den[0]*u+den[1]*s+den[2]) for u,s in v]
 return min(y),max(y)
def optimize(reg,n,d):
 vals=[]
 for _,poly,abc in reg:
  if not poly:continue
  # t=1/(d'x+d0), y=t*x. A y - b*t<=0. d'y+d0*t=1.
  A=[[float(a),float(b),-float(c)] for a,b,c in abc]
  for k in [1,-1]:
   q=linprog([float(k*x) for x in n],A_ub=A,b_ub=np.zeros(len(A)),A_eq=[[float(x) for x in d]],b_eq=[1],bounds=[(None,None),(None,None),(0,None)],method='highs')
   assert q.success;qv=q.fun*k;truth=[float((n[0]*u+n[1]*s+n[2])/(d[0]*u+d[1]*s+d[2])) for u,s in poly]
   assert abs(qv-(min(truth) if k==1 else max(truth)))<1e-7
   vals.append(qv)
 return (min(vals),max(vals))
def main():
 rng=np.random.default_rng(13103);count=0
 for i in range(100):
  u,s=map(lambda x:F(int(x),1000),rng.integers(100,900,2))
  rows=[]
  for p in rng.integers(50,951,5):
   p=F(int(p),1000);b=p*u+(1-p)*s;rows.append(('row',p,b))
  reg=regions(rows,F('.0025'),F('.01'))
  n=tuple(F(int(x),100) for x in rng.integers(-100,101,3))
  den=(F(1,4),F(1,2),F(1,4))
  a=ratio(reg,n,den);b=optimize(reg,n,den)
  assert np.allclose(list(map(float,a)),b,rtol=0,atol=1e-7);count+=1
 # Empty, zero & positive-degenerate branch geometry.
 empty=regions([('a',F(0),F(1,4)),('b',F(0),F(3,4))],F(0),F(0))
 point=regions([('a',F(0),F(1,4)),('b',F(1),F(1,2))],F(0),F(0))
 zero=regions([('a',F(0),F(0))],F(0),F(0))
 assert ratio(empty,(F(1),F(0),F(0)),(F(0),F(1),F(0))) is None
 assert ratio(zero,(F(1),F(0),F(0)),(F(0),F(1),F(0))) is None
 assert ratio(point,(F(1),F(0),F(0)),(F(0),F(1),F(0)))==(F(2),F(2))
 out={'fractional_oracle_cases':count,'boundary_tests':3,'seed':13103}
 print(out);Path('verified').mkdir(exist_ok=True);Path('verified/ratio_qa.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
