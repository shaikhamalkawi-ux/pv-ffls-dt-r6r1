"""Additional descriptive coverage diagnostics after primary threshold results.
Exploratory thresholds based on development calibration labels only; not pre-registered.
Always-above comparator exposes class imbalance. No refitting using held sites.
"""
from pathlib import Path
import sys,json
import pandas as pd,numpy as np
P=Path(sys.argv[1]);d=pd.read_csv(P/'brazil_decision_ledger.csv');s=pd.read_csv(P/'brazil_daily_states.csv')
x=d[(d['mode']=='primary')&(d.scale=='daily')&(d.threshold==.9)].copy()
x['finite_band']=x.lo.notna()&x.hi.notna()
x['width']=x.hi-x.lo
x['abs_mid_error']=(x.observed-(x.lo+x.hi)/2).abs()
x['signed_mid_error']=(x.lo+x.hi)/2-x.observed
x['miss_distance']=np.maximum.reduce([x.lo-x.observed,x.observed-x.hi,np.zeros(len(x))])
out=x.groupby(['site','model','method']).agg(n=('covered','size'),finite=('finite_band','sum'),covered=('covered','sum'),width=('width','mean'),mae_mid=('abs_mid_error','mean'),bias_mid=('signed_mid_error','mean'),mean_miss_distance=('miss_distance','mean')).reset_index()
out.to_csv(P/'brazil_interval_quality.csv',index=False)
dev=s[(s['mode']=='primary')&(s.role=='development')&(s.split=='cal')].groupby(['site','day'])[['dc1','dc2','ac1','ac2']].sum()
v=(dev.ac1+dev.ac2)/(dev.dc1+dev.dc2)
thdev=float(v.median());thlow=float(v.quantile(.1))
ch=[]
for th,kind in [(.85,'frozen'),(.90,'frozen'),(.95,'frozen'),(thlow,'exploratory_dev_cal_p10'),(thdev,'exploratory_dev_cal_median')]:
 for (site,model,method),g in x.groupby(['site','model','method']):
  above=g.observed>th;below=g.observed<th;up=g.lo>th;down=g.hi<th
  issue=up|down;wrong=(up&~above)|(down&~below)
  ch.append(dict(threshold=th,kind=kind,site=site,model=model,method=method,n=len(g),actual_above=int(above.sum()),actual_below=int(below.sum()),ties=int((~above&~below).sum()),issued=int(issue.sum()),wrong=int(wrong.sum()),covered=int(g.covered.sum()),always_above_wrong=int((~above).sum())))
pd.DataFrame(ch).to_csv(P/'brazil_threshold_diagnostic.csv',index=False)
# Hierarchical site/day 7-day circular blocks, fixed sites and calendar slots.
# Difference in coverage: load versus joint, weighted equally over held sites.
rng=np.random.default_rng(13104);boot=[]
for model,g in x.groupby('model'):
 aa=g[g.method=='joint'];bb=g[g.method=='load']
 w=aa[['site','period','covered']].merge(bb[['site','period','covered']],on=['site','period'],suffixes=('_joint','_load'),validate='one_to_one')
 site_arrays=[]
 for site,z in w.groupby('site'):
  dates=pd.date_range(z.period.min(),z.period.max(),freq='D').strftime('%Y-%m-%d')
  z=z.set_index('period').reindex(dates)
  a=z.covered_joint.notna().to_numpy();delta=(z.covered_load.eq(True).astype(int)-z.covered_joint.eq(True).astype(int)).to_numpy()
  N=len(a);idx=((rng.integers(N,size=(1000,int(np.ceil(N/7))))[:,:,None]+np.arange(7))%N).reshape(1000,-1)[:,:N]
  n=a[idx].sum(1);value=np.divide((delta[idx]*a[idx]).sum(1),n,out=np.full(1000,np.nan),where=n>0)
  site_arrays.append(value)
 arr=np.array(site_arrays);L=len(arr);ri=rng.integers(L,size=(1000,L));j=rng.integers(1000,size=(1000,L));vals=np.nanmean(arr[ri,j],axis=1)
 lo,hi=np.nanquantile(vals,[.025,.975]);obs=(w.covered_load.astype(int)-w.covered_joint.astype(int)).groupby(w.site).mean().mean()
 boot.append(dict(model=model,sites=L,macro_coverage_delta=obs,lo=lo,hi=hi,metric='load minus joint, 7-day/site bootstrap'))
pd.DataFrame(boot).to_csv(P/'brazil_coverage_delta_bootstrap.csv',index=False)
print('development calibration exploratory cutoffs',thlow,thdev)
