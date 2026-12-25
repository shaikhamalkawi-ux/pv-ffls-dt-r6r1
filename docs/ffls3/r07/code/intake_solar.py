import argparse,zipfile,hashlib,json
from pathlib import Path
import pandas as pd,numpy as np
def intake(zfile,out,guard=False):
 p=Path(out);p.mkdir(parents=True,exist_ok=True)
 z=zipfile.ZipFile(zfile);assert z.testzip() is None
 def read(n,**kw):return pd.read_csv(z.open(next(x for x in z.namelist() if x.endswith('/'+n))),**kw)
 dev=read('devices.csv');st=read('stations.csv')
 assert dev.device_hash_id.is_unique and st.station_hash_id.is_unique
 dev=dev.merge(st[['station_hash_id','name']],on='station_hash_id',suffixes=('','_station'),validate='many_to_one')
 raw=[];source_audit=[]
 for src,name in [(1,'solis_energy_production.csv'),(2,'fusionsolar_energy_production.csv')]:
  d=read(name,usecols=['device_hash_id','measured_ts','ac_power','dc_power']);d['measured_ts']=pd.to_datetime(d.measured_ts,errors='coerce')
  n=len(d);dup=d.duplicated(['device_hash_id','measured_ts'],keep=False)
  grid=d.measured_ts.notna()&(d.measured_ts.dt.minute%15==0)&(d.measured_ts.dt.second==0)&(d.measured_ts.dt.microsecond==0)
  q=d[~dup&grid].copy();q['source']=src
  source_audit.append(dict(source=src,rows=n,duplicate_rows=int(dup.sum()),quarter_hour_unique=len(q),negative_ac=int((q.ac_power<0).sum()),negative_dc=int((q.dc_power<0).sum()),known_devices=int(q.device_hash_id.isin(dev.device_hash_id).sum())))
  raw.append(q)
 d=pd.concat(raw,ignore_index=True);assert not d.duplicated(['device_hash_id','measured_ts']).any()
 assert d.merge(dev[['device_hash_id','source']],on=['device_hash_id','source'],how='inner').shape[0]==len(d)
 # Exploratory conservative capacity screen, post-intake: retain the full unfiltered analysis.
 if guard:
  d=d.merge(dev[['device_hash_id','max_power']],on='device_hash_id',validate='many_to_one')
  bad=(d.max_power>0)&(abs(d.ac_power)>5*d.max_power)
  removed=d[bad].copy();removed.to_csv(p/'capacity_guard_removed_slots.csv',index=False)
  d=d[~bad].copy()
 pairs=[];daily=[]
 for si,(s,m) in enumerate(dev.sort_values('station_hash_id').groupby('station_hash_id'),1):
  ids=sorted(m.device_hash_id); name=f'SM{si:02d}'
  for j in range(0,len(ids)-1,2):
   l,r=ids[j:j+2];pair=f'{name}-P{j//2+1:02d}'
   x=d[d.device_hash_id==l][['measured_ts','ac_power','dc_power']].merge(d[d.device_hash_id==r][['measured_ts','ac_power','dc_power']],on='measured_ts',suffixes=('1','2'),validate='one_to_one')
   q=x[np.isfinite(x[['dc_power1','dc_power2','ac_power1','ac_power2']]).all(axis=1)&(x.dc_power1>.5)&(x.dc_power2>.5)].copy()
   q['day']=q.measured_ts.dt.strftime('%Y-%m-%d');q['slots']=1
   g=q.groupby('day',as_index=False)[['dc_power1','ac_power1','dc_power2','ac_power2','slots']].sum().rename(columns={'dc_power1':'dc1','ac_power1':'ac1','dc_power2':'dc2','ac_power2':'ac2'})
   g=g[g.slots>=4].sort_values('day').reset_index(drop=True);g['site']=pair;g['plant']=name
   g['split']=np.where(g.index<56,'commission','test');ok=len(g)>=70
   pairs.append(dict(plant=name,station_hash=s,station_name=m.name_station.iloc[0],vendor=int(m.source.iloc[0]),pair=pair,left=l,right=r,common_slots=len(x),qualified_slots=len(q),eligible_days=len(g),scored=int(ok),first=g.day.min() if len(g) else '',last=g.day.max() if len(g) else ''))
   if ok:daily.append(g)
  if len(ids)%2:pairs.append(dict(plant=name,station_hash=s,station_name=m.name_station.iloc[0],vendor=int(m.source.iloc[0]),pair='',left=ids[-1],right='',scored=0))
 a=pd.DataFrame(pairs);a.to_csv(p/'intake_pairs.csv',index=False)
 g=pd.concat(daily,ignore_index=True);g.to_csv(p/'daily.csv',index=False)
 result=dict(sha256=hashlib.sha256(Path(zfile).read_bytes()).hexdigest(),files=len(z.namelist()),stations=len(st),devices=len(dev),raw=source_audit,eligible_pairs=int(a.scored.sum()),eligible_plants=g.plant.nunique(),pair_days=len(g),test_days=int((g.split=='test').sum()),days_ratio_above_one=int(((g.ac1+g.ac2)>(g.dc1+g.dc2)).sum()))
 (p/'intake.json').write_text(json.dumps(result,indent=2));print(result)
if __name__=='__main__':
 import sys;intake(sys.argv[1],sys.argv[2],len(sys.argv)>3 and sys.argv[3]=="guard")
