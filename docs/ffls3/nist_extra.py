from nist_poly import *
from collections import Counter
train=[x for x in load('nist_monthly.csv','month') if x[0].startswith('2015')]
# Exact interval bracket for minimum feasible additive response half-width; monotonic nesting.
lo,hi=F(0),F('.02');assert limits(regions(train,R,lo),F(1,2)) is None and limits(regions(train,R,hi),F(1,2)) is not None
for _ in range(26):
 mid=(lo+hi)/2
 if limits(regions(train,R,mid),F(1,2)) is None:lo=mid
 else:hi=mid
lp=[]
for sign in (1,-1):
 cons=constraints(train,R,F(0),sign);A=[[float(a),float(b),0 if i<5 else -1] for i,(a,b,c) in enumerate(cons)];B=[float(c) for a,b,c in cons]
 q=linprog([0,0,1],A_ub=A,b_ub=B,bounds=[(None,None),(None,None),(0,None)],method='highs');assert q.success;lp.append(float(q.fun))
assert float(lo)-1e-8<=min(lp)<=float(hi)+1e-8
P=list(csv.DictReader(open('nist_pairs.csv')));summ={}
for h in HS:
 rows=[x for x in P if F(x['h'])==h];summ[str(float(h))]={'count':len(rows),'J':dict(Counter(x['J_state'] for x in rows)),'H':dict(Counter(x['H_state'] for x in rows))}
# Exact-case tests including singleton, line, and empty region; row constraints on exact p=0,1.
for rows,expected in [([('A',F(0),F(2,5)),('B',F(1),F(3,5))],(F(1,2),F(1,2))),([('A',F(0),F(2,5))],(F(1,5),F(7,10))),([('A',F(0),F(2,5)),('B',F(0),F(3,5))],None)]:
 reg=regions(rows,F(0),F(0)); assert limits(reg,F(1,2))==expected;oracle(reg,F(1,2))
# Nested envelopes at every test share for all feasible scenarios.
count=0
regs=[regions(train,R,h) for h in HS]
for x in load('nist_monthly.csv','month')+load('nist_daily.csv','day'):
 j=None
 for reg in regs:
  z=limits(reg,x[1]);
  if j:assert z[0]<=j[0]<=j[1]<=z[1];count+=1
  if z:j=z
out={'minimum_h_bracket':[float(lo),float(hi)],'minimum_h_branch_lp':lp,'pair_summary':summ,'degenerate_LP_checks':12,'nested_query_checks':count};open('nist_extra.json','w').write(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
