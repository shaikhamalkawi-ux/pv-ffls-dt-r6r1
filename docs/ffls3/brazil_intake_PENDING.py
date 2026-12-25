"""Pending BR-PVGen v2 source admission; NOT executed on measurements.
Download official inverter ZIP and supply its path. Produces matched 15-min daily
power sums on first two stable inverter IDs per plant and whole-site split.
No site capacity assumption is invented. Ambient station join and capacity
mapping must be verified before applying NIST's normalized-state model.
"""
import sys,json,ast,hashlib,zipfile
from pathlib import Path
import pandas as pd,numpy as np
FILE=Path(sys.argv[1]);OUT=Path(sys.argv[2] if len(sys.argv)>2 else 'brazil_intake');OUT.mkdir(exist_ok=True)
MD5='fbdb7cdb328a3e6ffb470f95bc56bcf4'
def checksum(fn,alg):
 h=hashlib.new(alg)
 with fn.open('rb') as f:
  for part in iter(lambda:f.read(1<<20),b''):h.update(part)
 return h.hexdigest()
assert checksum(FILE,'md5')==MD5,'publisher MD5 mismatch; do not use'
AC='total_active_power_w';DC='total_dc_power_w';cols=['datetime','ps_id','inverter_id',AC,DC,'interpolated_keys']
def flag(x):
 try:
  try:d=json.loads(x)
  except (ValueError,TypeError):d=ast.literal_eval(x)
  if not isinstance(d,dict):return None
  if any(k not in d or not isinstance(d[k],bool) for k in (AC,DC)):return None
  return any(d[k] for k in (AC,DC))
 except (ValueError,TypeError,SyntaxError):return None
rows=[];counts=[]
with zipfile.ZipFile(FILE) as z:
 for member in sorted(n for n in z.namelist() if n.endswith('_inverter.csv')):
  a=pd.read_csv(z.open(member),usecols=cols);n=len(a)
  assert a.ps_id.nunique()==1
  site=str(a.ps_id.iloc[0]);role='held_out' if int(hashlib.sha256(site.encode()).hexdigest(),16)%5==0 else 'development'
  ids=sorted(a.inverter_id.dropna().unique())
  if len(ids)<2:counts.append(dict(site=site,role=role,raw=n,reason='fewer_than_two_inverters'));continue
  a=a[a.inverter_id.isin(ids[:2])].copy();a['timestamp']=pd.to_datetime(a.datetime,utc=True,errors='coerce')
  assert a.timestamp.notna().all() and (a.timestamp.dt.minute%15==0).all() and (a.timestamp.dt.second==0).all() and not a.duplicated(['inverter_id','timestamp']).any()
  a['flag']=a.interpolated_keys.map(flag);a[AC]=pd.to_numeric(a[AC],errors='coerce');a[DC]=pd.to_numeric(a[DC],errors='coerce')
  p,q=[a[a.inverter_id==i].set_index('timestamp')[[AC,DC,'flag']] for i in ids[:2]]
  g=p.join(q,how='inner',lsuffix='1',rsuffix='2')
  power=[AC+'1',DC+'1',AC+'2',DC+'2'];admit=np.isfinite(g[power]).all(axis=1)&(g[power]>0).all(axis=1)
  known=g.flag1.notna()&g.flag2.notna();strict=known&g.flag1.eq(False)&g.flag2.eq(False)
  counts.append(dict(site=site,role=role,raw=n,selected_inverters=list(map(str,ids[:2])),common=len(g),finite_positive=int(admit.sum()),known_flags=int(known.sum()),strict=int((admit&strict).sum())))
  for mode,gate in [('strict',admit&strict),('include_interpolated',admit&known)]:
   d=g.loc[gate,power].copy();d['day']=d.index.strftime('%Y-%m-%d');agg=d.groupby('day')[power].sum()*.25 # Wh
   agg['intervals']=d.groupby('day').size();agg['eligible']=agg.intervals>=4;agg['site']=site;agg['role']=role;agg['mode']=mode
   rows.append(agg.reset_index())
pd.concat(rows).to_csv(OUT/'matched_daily_wh_PENDING_STAGE1.csv',index=False)
(OUT/'manifest.json').write_text(json.dumps(dict(source=str(FILE),sha256=checksum(FILE,'sha256'),publisher_md5=MD5,counts=counts,scientific_status='STAGE1_ONLY; capacity and ambient joins required before fitting'),indent=2))
