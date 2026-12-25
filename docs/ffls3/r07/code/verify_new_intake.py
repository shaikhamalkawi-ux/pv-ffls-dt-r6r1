"""Independent stdlib CSV cross-check of additional R07 source intake; all admitted daily rows."""
from pathlib import Path
from collections import defaultdict,Counter
import datetime as dt,csv,zipfile,math,sys,json
import pandas as pd,numpy as np
def add(A,k,v):
 a=A[k]
 for i,x in enumerate(v):a[i]+=x
 a[4]+=1
def check(A,p):
 g=pd.read_csv(p);eligible={k:v for k,v in A.items() if v[4]>=4}
 assert len(g)==len(eligible),(p,len(g),len(eligible))
 for z in g.itertuples():
  assert np.allclose(eligible[(z.site,z.day)],[z.dc1,z.ac1,z.dc2,z.ac2,z.slots],rtol=1e-11,atol=1e-8),(p,z.site,z.day)
 return len(g)
def pvdb(root):
 A=defaultdict(lambda:[0.,0.,0.,0.,0])
 for s,i,j in [(14500,30171,30172),(14502,30175,30176)]:
  f=root/'raw'/f'{s}_ac_20140101_20141231_corrected.csv'
  with f.open() as h:rows=list(csv.DictReader(h))
  t=[dt.datetime.fromisoformat(x['measured_on']) for x in rows];b=[x.replace(minute=x.minute//15*15,second=0,microsecond=0) for x in t];counts=Counter(b)
  for x,k,q in zip(rows,b,t):
   if counts[k]!=1:continue
   try:v=[float(x[f'{c}_inv_{n}']) for n in [i,j] for c in ['dc_power','ac_power']]
   except(ValueError,TypeError):continue
   if -1e6 in v or not all(map(math.isfinite,v)) or min(v[0],v[2])<=.5:continue
   add(A,(f'{s}-P01',q.date().isoformat()),v)
 return check(A,root/'results/pvdb/daily.csv')
def solar(root):
 m=pd.read_csv(root/'results/solarmagix/intake_pairs.csv');m=m[m.scored==1];ids=set(m.left)|set(m.right)
 d={i:{} for i in ids}
 with zipfile.ZipFile(root/'raw/SolarMagix_V2_DownloadAll_PUBLISHER.zip') as z:
  import io
  f=next(x for x in z.namelist() if x.endswith('/fusionsolar_energy_production.csv'))
  with z.open(f) as h:
   for x in csv.DictReader(io.TextIOWrapper(h)):
    i=x['device_hash_id']
    if i not in ids:continue
    t=dt.datetime.fromisoformat(x['measured_ts'])
    if t.minute%15 or t.second or t.microsecond:continue
    try:v=[float(x[k]) for k in ['dc_power','ac_power']]
    except ValueError:continue
    assert t not in d[i]
    d[i][t]=v
 out=[]
 guard=pd.read_csv(root/'results/solarmagix_guard/capacity_guard_removed_slots.csv')
 excluded={(r.device_hash_id,dt.datetime.fromisoformat(r.measured_ts)) for r in guard.itertuples()}
 for guarded in [False,True]:
  A=defaultdict(lambda:[0.,0.,0.,0.,0])
  for x in m.itertuples():
   l,r=d[x.left],d[x.right]
   for t in l.keys()&r.keys():
    if guarded and ((x.left,t) in excluded or (x.right,t) in excluded):continue
    v=l[t]+r[t]
    if not all(map(math.isfinite,v)) or min(v[0],v[2])<=.5:continue
    add(A,(x.pair,t.date().isoformat()),v)
  out.append(check(A,root/'results'/('solarmagix_guard' if guarded else 'solarmagix')/'daily.csv'))
 return out
if __name__=='__main__':
 root=Path(sys.argv[1]);a=pvdb(root);b,c=solar(root);r=dict(PVDB_days=a,SolarMagix_days=b,SolarMagix_guard_days=c,status='PASS');print(r);(root/'results/independent_raw_crosscheck.json').write_text(json.dumps(r,indent=2))
