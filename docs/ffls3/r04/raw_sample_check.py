"""Independent streaming DictReader replay of one eligible held-out test date per site."""
import csv,zipfile,math,sys,json
from pathlib import Path
import pandas as pd
root=Path(sys.argv[1]);out=Path(sys.argv[2]);dc_only='--dc-only' in sys.argv
a=pd.read_csv(out/'brazil_source_audit.csv');s=pd.read_csv(out/'brazil_daily_states.csv')
A='total_active_power_w';D='total_dc_power_w';T='ambient_temperature_celsius'
def ok(r,k):
 try:
  v=float(r[k]);n=float(r['document_count_'+k]);fl=r.get('interpolated_keys_'+k,'').lower().strip()
  return v if math.isfinite(v) and n>0 and fl not in ('true','1') else None
 except (KeyError,ValueError,TypeError):return None
results=[]
with zipfile.ZipFile(root/'BR-PVGen_inverter.zip') as iz,zipfile.ZipFile(root/'BR-PVGen_meteorological.zip') as wz:
 im={Path(n).stem:n for n in iz.namelist() if n.endswith('.csv')};wm={Path(n).stem:n for n in wz.namelist() if n.endswith('.csv')}
 import io
 for site,g in s[(s['mode']=='primary')&(s.role=='held_out')&(s.split=='test')].groupby('site'):
  day=sorted(g.day.unique())[len(g.day.unique())//2];g=g[g.day==day]
  row=a[(a.site==site)&(a['mode']=='primary')].iloc[0]
  ids=[str(int(row.id1)),str(int(row.id2))]
  d=[{},{}];weather={}
  for r in csv.DictReader(io.TextIOWrapper(iz.open(im[site]),encoding='utf-8')):
   if r['datetime'][:10]!=day or r['inverter_id'] not in ids:continue
   av,dv=ok(r,A),ok(r,D)
   if av is not None and dv is not None and dv>0:d[ids.index(r['inverter_id'])][r['datetime']]=(dv,av)
  if not dc_only:
   for r in csv.DictReader(io.TextIOWrapper(wz.open(wm[site]),encoding='utf-8')):
    if r['datetime'][:10]!=day:continue
    v=ok(r,T)
    if v is not None:weather[r['datetime']]=v
  times=set(d[0])&set(d[1])
  if not dc_only:times &= set(weather)
  states={}
  for t in times:
   v=(*d[0][t],*d[1][t]);load=0 if (v[0]+v[2])/row.scale_w<.2 else 1 if (v[0]+v[2])/row.scale_w<.5 else 2
   thermal=-1 if dc_only else int(weather[t]>=20);states.setdefault((load,thermal),[]).append(v)
  assert set(states)==set(zip(g.load,g.thermal)),(site,states.keys())
  for r in g.itertuples():
   v=states[r.load,r.thermal];assert len(v)==r.slots
   for j,k in enumerate(['dc1','ac1','dc2','ac2']):
    val=round(math.fsum(x[j] for x in v)*1000);assert abs(val-getattr(r,k))<=1,(site,day,k,val,getattr(r,k))
  results.append(dict(site=site,day=day,slots=len(times),state_rows=len(states)))
  print(site,day,len(times),flush=True)
(out/'raw_sample_check.json').write_text(json.dumps(dict(sites=len(results),days=len(results),all_pass=True,results=results),indent=2))
