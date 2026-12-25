"""Independent count and join consistency audit; no fitting code imported."""
import sys,json,hashlib
from pathlib import Path
import pandas as pd,numpy as np
P=Path(sys.argv[1]);a=pd.read_csv(P/'brazil_source_audit.csv');day=pd.read_csv(P/'brazil_daily_eligibility.csv');st=pd.read_csv(P/'brazil_daily_states.csv');d=pd.read_csv(P/'brazil_decision_ledger.csv');s=pd.read_csv(P/'brazil_site_metrics.csv');fit=json.loads((P/'brazil_fit_audit.json').read_text())
assert not a.duplicated(['site','mode']).any()
assert not day.duplicated(['site','mode','day']).any()
assert not st.duplicated(['site','mode','day','load','thermal']).any()
for r in a.itertuples():assert r.role==('held_out' if int(hashlib.sha256(r.site.encode()).hexdigest(),16)%5==0 else 'development')
assert (day.outcome_available<=day.input_eligible).all()
e=day[day.outcome_available].set_index(['site','mode','day'])
ss=st.groupby(['site','mode','day']).agg(slots=('slots','sum'),dc1=('dc1','sum'),dc2=('dc2','sum'),ac1=('ac1','sum'),ac2=('ac2','sum'))
assert set(e.index)==set(ss.index)
assert (e.slots.reindex(ss.index)==ss.slots).all()
q=(ss.ac1+ss.ac2)/(ss.dc1+ss.dc2)
check=d[d.scale=='daily'].merge(q.rename('expected').reset_index(),left_on=['site','mode','period'],right_on=['site','mode','day'],how='left',validate='many_to_one')
assert np.max(abs(check.expected-check.observed))<1e-12
i=(d.lo>d.threshold)|(d.hi<d.threshold)
w=((d.lo>d.threshold)&(d.observed<=d.threshold))|((d.hi<d.threshold)&(d.observed>=d.threshold))
c=d.observed.between(d.lo,d.hi)
assert np.array_equal(i,d.issued) and np.array_equal(w,d.wrong) and np.array_equal(c,d.covered)
assert not d.duplicated(['mode','site','model','scale','period','method','threshold']).any()
keys=['mode','model','scale','threshold','method','site']
t=d.groupby(keys).agg(n=('issued','size'),issued=('issued','sum'),wrong=('wrong','sum'),covered=('covered','sum')).reset_index()
j=t.merge(s,on=keys,suffixes=('_calc','_reported'),validate='one_to_one')
for k in ['n','issued','wrong','covered']:assert (j[k+'_calc']==j[k+'_reported']).all()
for item in fit:
 if item['model']=='frozen':assert all(int(hashlib.sha256(x.encode()).hexdigest(),16)%5!=0 for x in item['fit_sites'])
out=dict(unique_decisions=len(d),daily_decisions_recomputed=len(check),daily_input_outcome_reconciliations=len(e),group_metrics_checked=len(j),site_split_checks=len(a),fit_polygons_lp_checks=sum(z['lp_checks'] for f in fit for z in f['polygons']),all_pass=True)
(P/'r04_independent_qa.json').write_text(json.dumps(out,indent=2));print(out)
# Whole-site bootstrap on macro-average site coverage/issuance and paired conditional error.
rng=np.random.default_rng(13104);primary=s[(s['mode']=='primary')&(s.threshold==.9)&(s.scale=='daily')];res=[]
for (model,method),g in primary.groupby(['model','method']):
 n=len(g);ix=rng.integers(n,size=(1000,n))
 for metric in ['issuance','coverage','risk']:
  v=g[metric].to_numpy();v=v[np.isfinite(v)]
  if len(v):
   draws=v[rng.integers(len(v),size=(1000,len(v)))].mean(1);lo,hi=np.quantile(draws,[.025,.975])
   res.append(dict(model=model,method=method,metric=metric,n_sites=len(v),mean=v.mean(),lo=lo,hi=hi))
pd.DataFrame(res).to_csv(P/'brazil_site_bootstrap.csv',index=False)
m=pd.read_csv(P/'brazil_matched_issuance.csv')
if not m.empty:
 rr=[]
 for (model,method),g in m.dropna(subset=['delta_vs_joint']).groupby(['model','method']):
  # Group fixed nominal tiers, inferred from k and n with exact floor.
  for tier in [.1,.25,.5,.75]:
   h=g[g.k==(g.n*tier).astype(int)]
   if h.empty:continue
   v=h.delta_vs_joint.to_numpy();draw=v[rng.integers(len(v),size=(1000,len(v)))].mean(1);lo,hi=np.quantile(draw,[.025,.975])
   rr.append(dict(model=model,method=method,tier=tier,sites=len(v),mean_delta=v.mean(),lo=lo,hi=hi))
 pd.DataFrame(rr).to_csv(P/'brazil_matched_site_bootstrap.csv',index=False)
