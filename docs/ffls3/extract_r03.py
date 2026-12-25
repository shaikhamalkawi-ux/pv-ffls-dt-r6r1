"""NIST source replay and pair day/regime intake with complete calendar ledger."""
from pathlib import Path
import sys, hashlib, zipfile,json, os
import pandas as pd,numpy as np
from nist_extract import LOCKS
HERE=Path(__file__).resolve().parent/os.environ.get('R03_OUT','verified'); HERE.mkdir(exist_ok=True)
CAP={'canopy':243.,'ground':271.,'roof':73.}
PAIRS=[('canopy','ground'),('roof','ground'),('canopy','roof')]
GATES=[('main',60,.1),('gap30',30,.1),('gap120',120,.1),('den025',60,.25),('den050',60,.5)]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
def read(src,k,yr):
 key=k+str(yr)[2:];p=src/(key+'.zip')
 dig=sha(p)
 if key in LOCKS:assert (p.stat().st_size,dig)==LOCKS[key][:2]
 cols=['TIMESTAMP','InvPDC_kW_Avg','InvPAC_kW_Avg','AmbTemp_C_Avg']
 cache=Path(__file__).resolve().parent/'cache'/(key+'.csv')
 if os.environ.get('R03_CACHE')=='1':
  assert cache.exists()
  df=pd.read_csv(cache,usecols=cols)
 else:
  with zipfile.ZipFile(p) as z:
   df=pd.concat([pd.read_csv(z.open(n),usecols=cols) for n in z.namelist() if n.endswith('.csv')],ignore_index=True)
 assert len(df)==LOCKS[key][2] if key in LOCKS else len(df)>500000
 if key.startswith('roof'):assert dig=={'roof15':'6de601a5614283c1cc8af2d21f55a195fe60a83d1e165497611fdbe98da9e671','roof16':'fb0aa0d3edcf2102a697a1e642903dc5d61816f7c5fcbf4dda55452d9981355f'}[key]
 t=df.pop('TIMESTAMP').astype(str);assert t.str.fullmatch(r'20\d\d-\d\d-\d\d[ T]\d\d:\d\d:00-05:00').all() and t.is_unique and t.str.startswith(str(yr)).all()
 df.index=t.str.slice(0,16);df=df.rename(columns={'InvPDC_kW_Avg':'dc','InvPAC_kW_Avg':'ac','AmbTemp_C_Avg':'t'})[['dc','ac','t']];df=df.apply(pd.to_numeric,errors='coerce')
 print('read',key,len(df),flush=True)
 return df,dict(file=p.name,bytes=p.stat().st_size,sha256=dig,rows=len(df))
def run(src, pairs=PAIRS):
 ledger=[];reg=[];manifest={};intake=[]
 for yr in (2015,2016):
  ds={}
  for k in sorted(set(sum([list(p) for p in pairs],[]))):
   ds[k],manifest[k+str(yr)]=read(src,k,yr)
  for a,b in pairs:
   ca,cb=CAP[a],CAP[b];pair=a+'-'+b
   d=ds[a].join(ds[b],how='inner',lsuffix='1',rsuffix='2')
   cols=['dc1','ac1','dc2','ac2']
   finite=np.isfinite(d).all(axis=1)
   good=finite&(d.dc1>0)&(d.dc2>0)&(d.ac1>=.02*ca)&(d.ac2>=.02*cb)&(d.dc1<=2*ca)&(d.ac1<=2*ca)&(d.dc2<=2*cb)&(d.ac2<=2*cb)
   q=d.loc[good].copy();q['day']=q.index.str[:10]
   q['dc_total']=q.dc1+q.dc2;q['load']=np.searchsorted([.2,.5],q.dc_total/(ca+cb),side='right');q['thermal']=((q.t1+q.t2)/2>=20).astype(int)
   dates=pd.date_range(str(yr)+'-01-01',str(yr)+'-12-31').strftime('%Y-%m-%d')
   agg=q.groupby('day')[cols].sum().reindex(dates,fill_value=0)
   agg['minutes']=q.groupby('day').size().reindex(dates,fill_value=0);agg['common']=d.groupby(d.index.str[:10]).size().reindex(dates,fill_value=0);agg['finite']=d.loc[finite].groupby(d.loc[finite].index.str[:10]).size().reindex(dates,fill_value=0)
   agg['full_load_h']=(agg.dc1+agg.dc2)/(60*(ca+cb));agg.index.name='day'
   grp=q.groupby(['day','load','thermal'])[cols].sum();grp['minutes']=q.groupby(['day','load','thermal']).size();grp=grp.reset_index()
   for gate,mins,hours in GATES:
    x=agg.copy();x['eligible']=(x.minutes>=mins)&(x.full_load_h>=hours);x['reason']=np.where(x.minutes<mins,'insufficient_shared_operating_minutes',np.where(x.full_load_h<hours,'denominator_floor','eligible'));x=x.reset_index();x.insert(0,'pair',pair);x.insert(1,'gate',gate)
    y=grp[grp.day.isin(x.loc[x.eligible,'day'])].copy();y.insert(0,'pair',pair);y.insert(1,'gate',gate)
    # kW-minute x 1e6 for exact fractions.
    for f in cols:
     x[f]=np.rint(x[f]*1e6).astype('int64');y[f]=np.rint(y[f]*1e6).astype('int64')
    ledger.append(x);reg.append(y)
   intake.append(dict(pair=pair,year=yr,a_rows=len(ds[a]),b_rows=len(ds[b]),common=len(d),finite=int(finite.sum()),operating=int(good.sum()),ac_gt_dc1=int((q.ac1>q.dc1).sum()),ac_gt_dc2=int((q.ac2>q.dc2).sum())))
   print(intake[-1],flush=True)
 pd.concat(ledger).to_csv(HERE/'r03_intake_days.csv',index=False);pd.concat(reg).to_csv(HERE/'r03_regimes.csv',index=False)
 (HERE/'r03_source_manifest.json').write_text(json.dumps(dict(sources=manifest,counts=intake,gate=GATES),indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1] if len(sys.argv)>1 else '../sources'),PAIRS if '--cg-only' not in sys.argv else PAIRS[:1])
