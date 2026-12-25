import sys,json,re,hashlib
from pathlib import Path
import numpy as np,pandas as pd
def daily(d,cols,site,plant,mode):
 d=d[['measured_on']+cols].copy();d['measured_on']=pd.to_datetime(d.measured_on,errors='coerce')
 dup=d.duplicated('measured_on',keep=False);clock=d.measured_on.notna()&~dup
 if mode=='exact':clock&=(d.measured_on.dt.minute%15==0)&(d.measured_on.dt.second==0)
 else:
  # Publisher corrected PVDB native nominal 15-min timestamps drift in seconds.
  # Keep observations only if their local 15min bin is unique within pair; do not average or interpolate.
  bin=d.measured_on.dt.floor('15min');clock&=~bin.duplicated(keep=False)
 x=d[clock].copy();finite=np.isfinite(x[cols]).all(axis=1)
 q=x[finite&(x[cols[0]]>.5)&(x[cols[2]]>.5)].copy()
 q['day']=q.measured_on.dt.strftime('%Y-%m-%d');q['slots']=1
 q=q.rename(columns=dict(zip(cols,['dc1','ac1','dc2','ac2'])))
 g=q.groupby('day',as_index=False)[['dc1','ac1','dc2','ac2','slots']].sum()
 g=g[g.slots>=4].reset_index(drop=True);g['site']=site;g['plant']=plant;g['split']=np.where(g.index<56,'commission','test')
 y=(g.ac1+g.ac2)/(g.dc1+g.dc2)
 a=dict(site=site,rows=len(d),unique_clock_rows=int(clock.sum()),duplicate_clock_rows=int(dup.sum()),finite_rows=int(finite.sum()),eligible_slots=len(q),eligible_days=len(g),test_days=int((g.split=='test').sum()),above_one=int((y>1).sum()),negative_ratio=int((y<0).sum()),first=str(g.day.min()),last=str(g.day.max()))
 return g,a
def direct(src,out):
 src=Path(src);p=Path(out);p.mkdir(parents=True,exist_ok=True)
 m=json.loads((src/'manifest.json').read_text());assert len(m)==181 and all('error' not in x for x in m)
 for x in m: assert hashlib.sha256((src/x['file']).read_bytes()).hexdigest()==x['sha256']
 d=pd.concat([pd.read_csv(src/x['file']) for x in m],ignore_index=True)
 assert set(d.system_id)=={1278}
 cols=['inv1_dc_power_hw__3069','inv1_ac_power_hw__3070','inv2_dc_power_hw__3078','inv2_ac_power_hw__3079']
 # Distinguish from derived V*I, and check system-sum unit identity.
 f=d[cols].notna().all(axis=1)
 dc_err=d.dc_power__3080-100*(d[cols[0]]+d[cols[2]]);ac_err=d.ac_power__3081-100*(d[cols[1]]+d[cols[3]])
 meta={}
 for n,v,c,pp in [(1,'inv1_input_voltage__3063','inv1_input_current__3064',cols[0]),(2,'inv2_input_voltage__3072','inv2_input_current__3073',cols[2])]:
  a=d[[v,c,pp]].dropna();a=a[a[pp]>5];delta=a[v]*a[c]-100*a[pp]
  meta[str(n)]=dict(n=len(a),exact_VI_equals_DC=int((abs(delta)<1e-8).sum()),median_abs_diff_w=float(abs(delta).median()))
 d[cols]=d[cols]/10 # 1 hectowatt = 0.1 kW
 g,a=daily(d,cols,'1278-P01','1278','exact');assert len(g)>=70
 a.update(source_files=len(m),dc_sum_identity=int((abs(dc_err[f])<1e-7).sum()),ac_sum_identity=int((abs(ac_err[f])<1e-7).sum()),sum_comparable=int(f.sum()),vi_diagnostic=meta)
 g.to_csv(p/'daily.csv',index=False);(p/'intake.json').write_text(json.dumps(a,indent=2));print(a)
def pvdb(raw,out):
 p=Path(out);p.mkdir(parents=True,exist_ok=True);root=Path(raw);result=[];audit=[]
 # Fixed pairs are the two channel-complete device IDs (others lack any positive DC in corrected source).
 for s,ids in [(14500,[30171,30172]),(14502,[30175,30176])]:
  f=root/f'{s}_ac_20140101_20141231_corrected.csv';d=pd.read_csv(f)
  cols=[f'{k}_inv_{i}' for i in ids for k in ['dc_power','ac_power']]
  # Count explicit publisher sentinel and refuse it, not a ratio or performance screen.
  bad=(d[cols]==-1000000).any(axis=1)
  d.loc[bad,cols]=np.nan
  g,a=daily(d,cols,f'{s}-P01',str(s),'nominal');a['sentinel_rows']=int(bad.sum());a['source_sha256']=hashlib.sha256(f.read_bytes()).hexdigest();a['ids']=ids
  a['all_DC_positive_counts']={c:int((pd.to_numeric(d[c],errors='coerce')>0).sum()) for c in d if re.fullmatch(r'dc_power_inv_\d+',c)}
  if len(g)>=70:result.append(g)
  audit.append(a);print(a)
 pd.concat(result).to_csv(p/'daily.csv',index=False);(p/'intake.json').write_text(json.dumps(audit,indent=2))
if __name__=='__main__':
 if sys.argv[1]=='direct':direct(sys.argv[2],sys.argv[3])
 else:pvdb(sys.argv[2],sys.argv[3])
