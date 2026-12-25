"""PVDAQ 2107 external-source transfer, same-site disjoint device pairs.
DC proxy = product of published separately averaged voltage and current.
Never call the proxy an independently metered DC power or true efficiency.
Rules fixed before outcome computation: adjacent numeric pairs, 2019
commissioning, 2020 onward test, exact quarter-hour clocks; duplicate clocks
discarded; DC >0.5 kW per device, >=4 supported slots/day, all AC finite.
No outcome magnitude or ratio rule.
"""
import argparse,json,hashlib
from pathlib import Path
import numpy as np,pandas as pd
EXPECTED='b85a74a334d8a3a62e398abb673d3a5abd25631aced657d36259cd5e84a9dffc'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
def extract(raw,meta,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 h=sha(raw);assert h==EXPECTED,h
 j=json.loads(Path(meta).read_text());cols=pd.read_csv(raw,nrows=0).columns.tolist()
 pairs=[];reject=[];mapping={};header_aliases={}
 for i in range(1,25):
  c=[next((x for x in cols if x.startswith(f'inv_{i:02d}_{k}_')),None) for k in ('dc_current','dc_voltage','ac_power')]
  if None in c:continue
  for col,unit in zip(c,('A','V','kw')):
   key=col
   if key not in j['Metrics']:
    assert col=='inv_15_ac_power_inv_149653' and 'inv_15_ac_power_iinv_149653' in j['Metrics']
    key='inv_15_ac_power_iinv_149653';header_aliases[col]=key
   m=j['Metrics'][key];assert m['metric_id']==int(col.split('_')[-1]) and m['units']==unit and m['aggregation_type']=='avg' and m['calc_scale']==1
  mapping[i]=c
 for i in range(1,25,2):
  if i in mapping and i+1 in mapping:pairs.append((i,i+1))
  else:reject.append(dict(pair=f'{i:02d}-{i+1:02d}',reason='missing_required_column'))
 use=['measured_on']+[c for i,k in pairs for n in (i,k) for c in mapping[n]]
 parts=[];nrows=0;grid=0;minclock=None;maxclock=None
 for q in pd.read_csv(raw,usecols=use,chunksize=50000,low_memory=False):
  nrows+=len(q);t=pd.to_datetime(q.measured_on,errors='raise')
  minclock=t.min() if minclock is None else min(minclock,t.min());maxclock=t.max() if maxclock is None else max(maxclock,t.max())
  m=(t.dt.year>=2019)&(t.dt.minute%15==0)&(t.dt.second==0)&(t.dt.microsecond==0)
  if m.any():
   p=q.loc[m].copy();p['measured_on']=t.loc[m];parts.append(p);grid+=len(p)
 d=pd.concat(parts,ignore_index=True)
 dup=d.measured_on.duplicated(keep=False);dup_n=int(dup.sum());d=d[~dup].sort_values('measured_on').copy()
 d['day']=d.measured_on.dt.strftime('%Y-%m-%d')
 result=[];audit=[];elig=[]
 for i,k in pairs:
  site=f'CA_{i:02d}_{k:02d}';c1,v1,a1=mapping[i];c2,v2,a2=mapping[k]
  X=d[[c1,v1,a1,c2,v2,a2]].apply(pd.to_numeric,errors='coerce')
  dc1=X[c1]*X[v1]/1000;dc2=X[c2]*X[v2]/1000
  g=pd.DataFrame(dict(day=d.day,dc1=dc1,dc2=dc2,ac1=X[a1],ac2=X[a2]))
  gate=np.isfinite(dc1)&np.isfinite(dc2)&(X[c1]>0)&(X[v1]>0)&(X[c2]>0)&(X[v2]>0)&(dc1>.5)&(dc2>.5)
  g=g.loc[gate].copy();g['valid']=np.isfinite(g.ac1)&np.isfinite(g.ac2);g['slots']=1
  counts=g.groupby('day').agg(slots=('slots','sum'),valid=('valid','sum'))
  counts['eligible']=counts.slots>=4;counts['complete']=counts.eligible&(counts.slots==counts.valid)
  counts['site']=site;elig.append(counts.reset_index())
  days=counts[counts.complete].index
  z=g[g.day.isin(days)].groupby('day',as_index=False)[['dc1','ac1','dc2','ac2','slots']].sum()
  z['site']=site;z['split']=np.where(z.day<'2020-01-01','commission','test')
  y=(z.ac1+z.ac2)/(z.dc1+z.dc2)
  ncal=int((z.split=='commission').sum());ntest=int((z.split=='test').sum())
  audit.append(dict(site=site,grid_unique=len(d),dc_slots=int(gate.sum()),complete_ac_slots=int(g.valid.sum()),dc_eligible_days=int(counts.eligible.sum()),complete_days=len(z),ncal=ncal,ntest=ntest,above_one=int((y>1).sum()),below_zero=int((y<0).sum()),first=z.day.min(),last=z.day.max(),admitted=bool(ncal>=56 and ntest>0)))
  result.append(z)
 a=pd.DataFrame(audit);a.to_csv(out/'source_audit.csv',index=False);pd.concat(elig).to_csv(out/'eligibility.csv',index=False)
 z=pd.concat(result,ignore_index=True);z.to_csv(out/'daily.csv',index=False)
 (out/'source_manifest.json').write_text(json.dumps(dict(source='PVDAQ 2107 electrical v1',doi='10.25984/1846021',sha256=h,metadata_sha256=sha(meta),nrows=nrows,first=str(minclock),last=str(maxclock),grid_2019_plus=grid,duplicate_rows_removed=dup_n,unique_grid=len(d),pairs=pairs,rejected=reject,dc_proxy='mean(V)*mean(I)/1000, not mean(VI)',metadata_reported_time_span=[j['System']['first_timestamp'],j['System']['last_timestamp']],source_clock=j['System']['timezone_code'],header_aliases=header_aliases,mapping={str(i):mapping[i] for p in pairs for i in p}),indent=2))
 print(a.to_string(index=False));print('raw rows',nrows,'quarter-hour rows',grid,'duplicates',dup_n,'admitted pairs',int(a.admitted.sum()))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw');p.add_argument('meta');p.add_argument('out');a=p.parse_args();extract(a.raw,a.meta,a.out)
