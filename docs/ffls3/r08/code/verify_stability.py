"""Independent exact perturbation oracle for the robust width theorem."""
from fractions import Fraction as F
from random import Random
import json
from robust_repair import solve,exhaustive
rng=Random(201912);checks=0
for _ in range(500):
 n=rng.randint(2,9); e=F(rng.randint(1,10),37)
 I=[];J=[]
 for i in range(n):
  a=F(rng.randint(-30,30),11);b=a+F(rng.randint(0,20),11)
  # arbitrary signs, then retain valid ordering; sorting is nonexpansive.
  u=a+F(rng.randint(-10,10),10)*e;v=b+F(rng.randint(-10,10),10)*e
  I.append((a,b));J.append((min(u,v),max(u,v)))
 for r in range(n):
  a,w,_=solve(I,r);aa,ww,_=solve(J,r)
  assert abs(w-ww)<=e
  checks+=1
# Width stable, canonical shift need not be: r=1, two disjoint point intervals.
e=F(1,1000)
a,w,_=solve([(F(-2),F(-2)),(F(2),F(2))],1)
aa,ww,_=solve([(F(-2)-e,F(-2)-e),(F(2),F(2))],1)
assert w==ww==0 and abs(aa-a)==4
print(json.dumps({'perturbation_checks':checks,'canonical_shift_jump':float(abs(aa-a)),'epsilon':float(e),'width_change':float(abs(ww-w))},indent=2))
