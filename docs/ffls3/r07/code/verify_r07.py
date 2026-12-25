"""Independent arithmetic and raw source replay. No R06 source experiments rerun."""
import csv,json,sys,collections,datetime,math,zipfile
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import linprog
from transport import vertices
def verify(p,V):
 g=pd.read_csv(p/'daily.csv');a=pd.read_csv(p/'commissioning_audit.csv');s=pd.read_csv(p/'ledger.csv');r=pd.concat([pd.read_csv(p/'rolling_ledger.csv'),pd.read_csv(p/'split_ledger.csv')])
 # Independently evaluate from frozen vertices, no transport.bounds or translate invoked.
 expected={}
 for x in g.itertuples():
  share=x.dc1/(x.dc1+x.dc2);y=(x.ac1+x.ac2)/(x.dc1+x.dc2);e=[share*v[0]+(1-share)*v[1] for v in V];expected[(x.site,x.day)]=(y,min(e),max(e))
 for x in a.itertuples():
  cal=g[(g.site==x.site)&(g.split=='commission')].sort_values('day').head(x.k)
  test=g[(g.site==x.site)&(g.split=='test')];assert len(cal)==x.k and x.cal_last==cal.day.max()<test.day.min()==x.test_first
  e=[expected[(x.site,t)] for t in cal.day];A=max(y-u for y,l,u in e);B=min(y-l for y,l,u in e)
  lp=linprog([0,1],A_ub=[[-1,-1],[1,-1]]*len(e),b_ub=[x for y,l,u in e for x in (u-y,y-l)],bounds=[(None,None),(0,None)],method='highs')
  assert lp.success and abs(lp.fun-x.dilation)<1e-8 and abs(A-x.A)<1e-10 and abs(B-x.B)<1e-10
  assert all(l+x.shift-x.dilation-1e-10<=y<=u+x.shift+x.dilation+1e-10 for y,l,u in e)
 for z in [s,r]:
  assert not z.duplicated(['site','day','method']+(['k'] if 'k' in z else [])).any()
  assert np.all(z.lo<=z.hi)
  assert np.allclose(z.y,[expected[(x.site,x.day)][0] for x in z.itertuples()],rtol=1e-12,atol=1e-12)
  assert np.array_equal(z.covered,(z.lo<=z.y)&(z.y<=z.hi))
  assert np.allclose(z.width,z.hi-z.lo,rtol=1e-12,atol=1e-12)
  assert np.allclose(z.interval_score,z.hi-z.lo+20*np.maximum(0,np.maximum(z.lo-z.y,z.y-z.hi)),rtol=1e-12,atol=1e-12)
  sets=[set(zip(t.site,t.day)) for _,t in z.groupby(['k','method'] if 'k' in z else ['method'])]
  assert all(x==sets[0] for x in sets)
  assert sets[0]==set(zip(g[g.split=='test'].site,g[g.split=='test'].day))
 # Independent rolling chronology incl split-fit and calibration.
 for f in ['rolling_certificates.csv','split_certificates.csv']:
  c=pd.read_csv(p/f)
  for x in c.itertuples():
   prior=g[(g.site==x.site)&(g.day.str[:7]<x.month)].sort_values('day').tail(28)
   assert len(prior)==28 and x.cal_last==prior.day.max()<x.test_first
   if f.startswith('split'):assert x.train_first==prior.day.iloc[0] and x.train_last==prior.day.iloc[13]<x.cal_first==prior.day.iloc[14]
   else:assert x.cal_first==prior.day.iloc[0]
 # Verify summary metrics manually from ledger.
 for f,z in [('static_all_summary.csv',s[s.k==28]),('rolling_all_summary.csv',r)]:
  for x in pd.read_csv(p/f).itertuples():
   t=z[z.method==x.method];assert len(t)==x.n and t.covered.sum()==x.covered
   assert abs(t.interval_score.mean()-x.mean_interval_score)<1e-9
 out=dict(static_LP=len(a),static_ledger=len(s),rolling_ledger=len(r),rolling_updates=len(pd.read_csv(p/'rolling_certificates.csv')),same_days=True,status='PASS')
 (p/'verification.json').write_text(json.dumps(out,indent=2));print(p,out)
def raw_direct(root):
 # stdlib reconstruction of every 1278 date and all four channel sums, separate implementation.
 p=root/'raw/pvdaq_1278';rows=collections.defaultdict(lambda:[0.,0.,0.,0.,0])
 for f in p.glob('*.csv'):
  for x in csv.DictReader(f.open()):
   try:t=datetime.datetime.fromisoformat(x['measured_on']);v=[float(x[c])/10 for c in ['inv1_dc_power_hw__3069','inv1_ac_power_hw__3070','inv2_dc_power_hw__3078','inv2_ac_power_hw__3079']]
   except (ValueError,TypeError):continue
   if t.minute%15 or t.second or not all(map(math.isfinite,v)) or min(v[0],v[2])<=.5:continue
   a=rows[t.date().isoformat()]
   for i,k in enumerate(v):a[i]+=k
   a[4]+=1
 g=pd.read_csv(root/'results/direct/daily.csv')
 assert len(g)==len([x for x in rows.values() if x[4]>=4])
 for z in g.itertuples():assert np.allclose(rows[z.day],[z.dc1,z.ac1,z.dc2,z.ac2,z.slots],rtol=1e-12,atol=1e-9)
 print('Independent stdlib raw power reconciliation: all',len(g),'daily aggregates matched.')
if __name__=='__main__':
 root=Path(sys.argv[1]);V=vertices(root/'release/brazil_fit_audit.json')
 raw_direct(root)
 for name in ['direct','pvdb','solarmagix','solarmagix_guard']:verify(root/'results'/name,V)
