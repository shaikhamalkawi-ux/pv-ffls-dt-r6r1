"""Exploratory online-monthly replay, designed after one-time results.
All re-calibration uses exactly 28 prior eligible day outcomes before the
calendar month; no current/future month outcomes used. Same evaluation
dates and methods, except monthly updated local threshold is not evaluated
to avoid conflating threshold changes with method performance.
"""
import sys,json
from pathlib import Path
import pandas as pd,numpy as np
from scipy.optimize import lsq_linear
from transport import bounds,vertices,daily_brazil,translate,score
def run(g,V,path):
 g=bounds(g,V);g['month']=g.day.str[:7];result=[];cert=[]
 for pair,z in g.groupby('site'):
  z=z.sort_values('day');test=z[z.split=='test']
  for month,t in test.groupby('month'):
   c=z[z.month<month].tail(28)
   if len(c)<28:continue
   assert c.day.max()<t.day.min();A,B,s,w=translate(c);norm=float(c.invload.median())
   X=np.c_[np.ones(28),-c.invload/norm];fit=lsq_linear(X,c.y.to_numpy(),bounds=([0,0],[1,np.inf]));assert fit.success
   rad=float(np.max(abs(c.y-X@fit.x)));lo,hi=float(c.y.min()),float(c.y.max())
   cert.append(dict(site=pair,month=month,cal_first=c.day.min(),cal_last=c.day.max(),test_first=t.day.min(),n_test=len(t),A=A,B=B,shift=s,dilation=w,gate='frozen_compatible' if A<=0<=B else 'shift_only' if A<=B else 'shift_and_dilate'))
   for x in t.itertuples():
    pred=float(np.array([1,-x.invload/norm])@fit.x)
    for name,(l,u) in {'minimum_repair':(x.lo+s-w,x.hi+s+w),'local_range':(lo,hi),'local_loss':(pred-rad,pred+rad)}.items():
     result.append(dict(site=pair,day=x.day,month=month,method=name,y=x.y,lo=l,hi=u,covered=l<=x.y<=u,width=u-l,interval_score=score(x.y,l,u)))
 p=Path(path);a=pd.DataFrame(cert);d=pd.DataFrame(result);a.to_csv(p/'rolling_certificates.csv',index=False);d.to_csv(p/'rolling_ledger.csv',index=False)
 sm=d.groupby('method').agg(n=('covered','size'),covered=('covered','sum'),coverage=('covered','mean'),mean_width=('width','mean'),mean_interval_score=('interval_score','mean')).reset_index()
 sm.to_csv(p/'rolling_summary.csv',index=False);print(sm.to_string(index=False));print('monthly updates',len(a))
if __name__=='__main__':
 v=vertices(sys.argv[1]);run(daily_brazil(sys.argv[2]),v,sys.argv[3]);run(pd.read_csv(sys.argv[4]),v,sys.argv[5])
