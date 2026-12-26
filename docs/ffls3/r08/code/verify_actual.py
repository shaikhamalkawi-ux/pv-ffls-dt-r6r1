"""Independent sorted-prefix oracle for every observed certificate, and numerical ledger QA."""
from fractions import Fraction as F
import pandas as pd,numpy as np,json
from experiment import ROOT,OUT,NAMES,load
cert=pd.read_csv(OUT/'certificates.csv');inf=pd.read_csv(OUT/'influence.csv')
checks=0;ichecks=0
def ref(I,r):
 m=len(I)-r;best=None
 for A in sorted(set(a for a,b in I)):
  bs=sorted((b for a,b in I if a<=A),reverse=True)
  if len(bs)<m:continue
  B=bs[m-1];w=max(F(0),(A-B)/2);a=min(max(F(0),A-w),B+w)
  key=(w,abs(a),a)
  if best is None or key<best:best=key
 w,_,a=best;return float(a),float(w)
for name in NAMES:
 g=load(name)
 for (mode,site,window),z in cert[cert.cohort==name].groupby(['mode','site','window']):
  d=g[g.site==site].sort_values('day')
  c=d[d.split!='test'].head(28) if mode=='fixed' else d[d.day.str[:7]<window].tail(28)
  assert len(c)==28 and c.day.max()<z.test_first.min()
  I=[(F(str(y))-F(str(u)),F(str(y))-F(str(l))) for y,l,u in zip(c.y,c.lo,c.hi)]
  a0,w0=ref(I,0)
  for row in z.itertuples():
   a,w=ref(I,row.r)
   assert abs(a-row.shift)<2e-12 and abs(w-row.dilation)<2e-12 and row.retained>=28-row.r
   assert abs(a0-row.full_shift)<2e-12 and abs(w0-row.full_dilation)<2e-12
   checks+=1
  q=inf[(inf.cohort==name)&(inf['mode']==mode)&(inf.site==site)&(inf.window==window)].set_index('day')
  for j,day in enumerate(c.day):
   a,w=ref(I[:j]+I[j+1:],0);row=q.loc[day]
   da=abs(a0-a);dw=w0-w
   assert abs(da-row.shift_influence)<2e-12 and abs(dw-row.dilation_influence)<2e-12 and abs(da+dw-row.hausdorff_influence)<2e-12
   ichecks+=1
d=pd.read_csv(OUT/'new_ledger.csv.gz');y,l,u=d.y.to_numpy(),d.lo.to_numpy(),d.hi.to_numpy()
assert np.all(l<=u) and np.isfinite([y,l,u]).all()
assert np.array_equal((l<=y)&(y<=u),d.covered.to_numpy())
errors={}
for a in [.05,.1,.2]:
 independent=u-l+2/a*np.where(y<l,l-y,np.where(y>u,y-u,0))
 e=float(np.max(abs(independent-d[f'score_{a}'].to_numpy())));assert e<1e-9;errors[str(a)]=e
print(json.dumps({'observed_robust_certificates':checks,'observed_deletion_rows':ichecks,'new_prediction_rows':len(d),'max_score_error':errors,'status':'PASS'},indent=2))
