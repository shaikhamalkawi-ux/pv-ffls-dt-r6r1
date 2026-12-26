"""Minimum symmetric dilation of a common interval translation.
Primary: 28 early eligible days. Sensitivity: 7,14,56. No future target
used to construct a prediction. Retrospective R04 test reuse is disclosed.
"""
from pathlib import Path
from fractions import Fraction as F
import argparse,json,math
import numpy as np,pandas as pd
from scipy.optimize import linprog,lsq_linear
K=(7,14,28,56); ALPHA=.1

def vertices(path):
 a=json.loads(Path(path).read_text())
 z=next(z for z in a if z['mode']=='primary' and z['model']=='frozen')
 p=next(x for x in z['polygons'] if x['kind']=='joint')
 return np.array([v for b in p['vertices'] for v in b])

def daily_brazil(path):
 d=pd.read_csv(path);d=d[(d['mode']=='primary')&(d.role=='held_out')]
 g=d.groupby(['site','day','split'],as_index=False)[['dc1','ac1','dc2','ac2','slots']].sum()
 return g

def bounds(g,V):
 g=g.copy();g['p']=g.dc1/(g.dc1+g.dc2);g['y']=(g.ac1+g.ac2)/(g.dc1+g.dc2)
 vals=g.p.to_numpy()[:,None]*V[:,0]+(1-g.p.to_numpy()[:,None])*V[:,1]
 g['lo']=vals.min(axis=1);g['hi']=vals.max(axis=1)
 g['mlo']=g.p*V[:,0].min()+(1-g.p)*V[:,1].min()
 g['mhi']=g.p*V[:,0].max()+(1-g.p)*V[:,1].max()
 # scale invariant within source; inverse mean sampled pair DC, normalized by median calibration later.
 g['invload']=g.slots/(g.dc1+g.dc2)
 return g

def translate(c):
 # Policy exact for the decimal representation of the archived estimates.
 a=[F(str(y))-F(str(u)) for y,u in zip(c.y,c.hi)]
 b=[F(str(y))-F(str(l)) for y,l in zip(c.y,c.lo)]
 A=max(a);B=min(b)
 if A<=B: s=min(max(F(0),A),B);w=F(0)
 else:s=(A+B)/2;w=(A-B)/2
 assert all(x-w<=s<=z+w for x,z in zip(a,b))
 q=linprog([0,1],A_ub=[[-1,-1]]*len(a)+[[1,-1]]*len(b),
           b_ub=[-float(x) for x in a]+[float(x) for x in b],
           bounds=[(None,None),(0,None)],method='highs')
 assert q.success and abs(q.fun-float(w))<1e-8
 return float(A),float(B),float(s),float(w)

def score(y,l,u):return u-l+2/ALPHA*(max(l-y,0)+max(y-u,0))

def eval_source(g,V,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);g=bounds(g,V);ledger=[];audit=[]
 for site,d in g.groupby('site'):
  d=d.sort_values('day');ca=d[d.split.isin(['fit','cal','commission'])];te=d[d.split=='test']
  if len(ca)<56 or te.empty:continue
  assert ca.day.max()<te.day.min()
  for k in K:
   c=ca.head(k);A,B,s,w=translate(c);assert c.day.max()<te.day.min()
   med=float(c.y.median()); low=float(c.y.min());high=float(c.y.max())
   # Matched-k local physics-informed regression; loss term nonnegative, intercept not above 1.
   norm=float(c.invload.median());X=np.c_[np.ones(k),-c.invload/norm]
   fit=lsq_linear(X,c.y.to_numpy(),bounds=([0,0],[1,np.inf]))
   assert fit.success
   rad=float(np.max(np.abs(c.y-X@fit.x)))
   # Predeclared commissioning class, not operational fault truth.
   th=med
   audit.append(dict(site=site,k=k,cal_first=c.day.iloc[0],cal_last=c.day.iloc[-1],test_first=te.day.iloc[0],test_last=te.day.iloc[-1],n_test=len(te),A=A,B=B,shift=s,dilation=w,gate='frozen_compatible' if A<=0<=B else 'shift_only' if A<=B else 'shift_and_dilate',cal_median=med,loss_eta=fit.x[0],loss_slope=fit.x[1],loss_radius=rad,loss_norm=norm))
   for t in te.itertuples():
    pred=float(np.array([1,-t.invload/norm])@fit.x)
    methods={'frozen_joint':(t.lo,t.hi),'frozen_marginal':(t.mlo,t.mhi),
          'minimum_repair':(t.lo+s-w,t.hi+s+w),
          'shift_only':(t.lo+s,t.hi+s),
          'local_range':(low,high),'local_loss':(pred-rad,pred+rad)}
    for m,(l,u) in methods.items():
     dec='above' if l>th else 'below' if u<th else 'unresolved'
     wrong=dec=='above' and t.y<=th or dec=='below' and t.y>=th
     ledger.append(dict(site=site,day=t.day,k=k,method=m,y=t.y,lo=l,hi=u,covered=l<=t.y<=u,width=u-l,interval_score=score(t.y,l,u),abs_center_error=abs(t.y-(l+u)/2),threshold=th,decision=dec,wrong=wrong,actual_above=t.y>th,actual_below=t.y<th))
 a=pd.DataFrame(audit);d=pd.DataFrame(ledger);assert not d.empty
 a.to_csv(out/'commissioning_audit.csv',index=False);d.to_csv(out/'ledger.csv',index=False)
 def agg(v):
  return pd.Series(dict(n=len(v),covered=int(v.covered.sum()),coverage=v.covered.mean(),mean_width=v.width.mean(),mean_interval_score=v.interval_score.mean(),center_MAE=v.abs_center_error.mean(),issued=int((v.decision!='unresolved').sum()),wrong=int(v.wrong.sum()),above=int(v.actual_above.sum()),below=int(v.actual_below.sum())))
 s=d.groupby(['k','method']).apply(agg,include_groups=False).reset_index();s.to_csv(out/'summary.csv',index=False)
 ss=d.groupby(['site','k','method']).apply(agg,include_groups=False).reset_index();ss.to_csv(out/'site_summary.csv',index=False)
 print(a[a.k==28].to_string(index=False));print(s[s.k==28].to_string(index=False))
 return a,d,s

def main():
 p=argparse.ArgumentParser();p.add_argument('--states');p.add_argument('--polygons',required=True);p.add_argument('--archive');p.add_argument('--source');p.add_argument('--out',required=True);a=p.parse_args();V=vertices(a.polygons)
 if a.states:
  g=daily_brazil(a.states);b=bounds(g,V)
  q=pd.read_csv(a.archive);q=q[(q['mode']=='primary')&(q.model=='frozen')&(q.scale=='daily')&(q.method=='joint')&(q.threshold==.90)]
  z=b[b.split=='test'].merge(q,left_on=['site','day'],right_on=['site','period'],suffixes=('_new','_old'),validate='one_to_one')
  assert len(z)==len(q)==585
  err=max(np.max(abs(z.lo_new-z.lo_old)),np.max(abs(z.hi_new-z.hi_old)),np.max(abs(z.y-z.observed)));assert err<1e-12
  print('R04 exact archive replay: 585 day rows; maximum absolute bound/target discrepancy',err)
 else:g=pd.read_csv(a.source)
 eval_source(g,V,a.out)
if __name__=='__main__':main()
