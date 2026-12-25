"""R07 only: inherited frozen vertices; new independent source cohorts, no previous-source rerun."""
from pathlib import Path
import sys,json
import pandas as pd,numpy as np
from scipy.optimize import lsq_linear
from transport import vertices,bounds,eval_source,translate,score
from rolling import run
def split_loss(g,V,p):
 d=bounds(g,V);d['month']=d.day.str[:7];result=[];cert=[]
 for pair,z in d.groupby('site'):
  z=z.sort_values('day');test=z[z.split=='test']
  for month,t in test.groupby('month'):
   c=z[z.month<month].tail(28)
   if len(c)<28:continue
   tr,ca=c.iloc[:14],c.iloc[14:];norm=float(tr.invload.median())
   X=np.c_[np.ones(14),-tr.invload/norm]
   fit=lsq_linear(X,tr.y.to_numpy(),bounds=([0,0],[1,np.inf]));assert fit.success and tr.day.max()<ca.day.min()<=ca.day.max()<t.day.min()
   rad=float(np.max(abs(ca.y-np.c_[np.ones(14),-ca.invload/norm]@fit.x)))
   cert.append(dict(site=pair,month=month,train_first=tr.day.min(),train_last=tr.day.max(),cal_first=ca.day.min(),cal_last=ca.day.max(),test_first=t.day.min(),n_test=len(t),radius=rad,norm=norm,eta=fit.x[0],beta=fit.x[1]))
   for x in t.itertuples():
    pred=float(np.array([1,-x.invload/norm])@fit.x);l=pred-rad;u=pred+rad
    result.append(dict(site=pair,day=x.day,month=month,method='split_local_loss',y=x.y,lo=l,hi=u,covered=l<=x.y<=u,width=u-l,interval_score=score(x.y,l,u)))
 pd.DataFrame(cert).to_csv(p/'split_certificates.csv',index=False)
 pd.DataFrame(result).to_csv(p/'split_ledger.csv',index=False)
def stats(p,d):
 p=Path(p);s=pd.read_csv(p/'ledger.csv');r=pd.concat([pd.read_csv(p/'rolling_ledger.csv'),pd.read_csv(p/'split_ledger.csv')],ignore_index=True)
 for z,mode in [(s[s.k==28].copy(),'static'),(r,'rolling')]:
  z=z.merge(d[['site','plant']].drop_duplicates(),on='site',validate='many_to_one')
  z['plant']=z.plant.astype(str)
  fun=dict(n=('covered','size'),covered=('covered','sum'),coverage=('covered','mean'),mean_width=('width','mean'),mean_interval_score=('interval_score','mean'))
  site=z.groupby(['plant','method']).agg(**fun).reset_index();site.to_csv(p/f'{mode}_plant_summary.csv',index=False)
  macro=site.groupby('method').agg(plants=('plant','size'),coverage=('coverage','mean'),mean_width=('mean_width','mean'),mean_interval_score=('mean_interval_score','mean'),coverage_min=('coverage','min'),coverage_max=('coverage','max')).reset_index();macro.to_csv(p/f'{mode}_macro_summary.csv',index=False)
  sm=z.groupby('method').agg(**fun).reset_index();sm.to_csv(p/f'{mode}_all_summary.csv',index=False);print(p,mode,sm.to_string(index=False),flush=True)
def main():
 root=Path(sys.argv[1]);V=vertices(root/'release/brazil_fit_audit.json')
 for name in ['direct','pvdb','solarmagix']:
  p=root/'results'/name;g=pd.read_csv(p/'daily.csv')
  eval_source(g,V,p);run(g,V,p);split_loss(g,V,p);stats(p,g)
if __name__=='__main__':main()
