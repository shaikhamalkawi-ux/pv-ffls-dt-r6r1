"""BR-PVGen v2 source intake; no AC response magnitude is an input gate.
Usage: python intake_r04.py /path/to/source /path/to/output
A day's response is available only on the identical DC+weather-supported slots.
Named columns; a blank flag is not proof of false; use documented count proxy.
"""
import sys,hashlib,json,zipfile,math
from pathlib import Path
import numpy as np,pandas as pd
from datetime import timedelta
SRC=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=True)
A='total_active_power_w';D='total_dc_power_w';T='ambient_temperature_celsius'
def sha(p,mode='sha256'):
 h=hashlib.new(mode)
 with p.open('rb') as f:
  for x in iter(lambda:f.read(2**20),b''):h.update(x)
 return h.hexdigest()
def field(k):return [k,'document_count_'+k,'interpolated_keys_'+k]
def flag(s):
 q=s.astype('string').str.lower().str.strip()
 if not q.dropna().isin(['true','false','1','0']).all():raise ValueError(f'Unexpected flags {q.dropna().unique()}')
 return q.isin(['true','1']),q.isin(['false','0'])
def qualified(a,k,mode):
 v=pd.to_numeric(a[k],errors='coerce')
 truth,false=flag(a['interpolated_keys_'+k])
 count=pd.to_numeric(a['document_count_'+k],errors='coerce')
 if mode=='strict':ok=false&(count>0)
 elif mode=='primary':ok=~truth&(count>0)
 else:ok=pd.Series(True,index=a.index)
 return v,np.isfinite(v)&ok
def read(z,n,cols,keys):
 header=pd.read_csv(z.open(n),nrows=0).columns
 required=['datetime','ps_id']+keys
 if any(c not in header for c in required):raise ValueError((n,'required key missing'))
 absent=[c for c in cols if c not in header]
 a=pd.read_csv(z.open(n),usecols=[c for c in cols if c in header],low_memory=False)
 for c in absent:a[c]=np.nan
 a.attrs['absent_fields']=absent
 a['timestamp']=pd.to_datetime(a.datetime,utc=True,errors='raise')
 assert (a.timestamp.dt.minute%15==0).all() and (a.timestamp.dt.second==0).all()
 assert a.ps_id.nunique()==1 and not a.duplicated(keys+['timestamp']).any(),(n,'duplicate or inconsistent site')
 return a
def role(site):return 'held_out' if int(hashlib.sha256(site.encode()).hexdigest(),16)%5==0 else 'development'
def counts(x):return int(x.sum())
m=json.loads((SRC/'BR-PVGen_inverter_manifest.json').read_text())
inv=SRC/'BR-PVGen_inverter.zip';met=SRC/'BR-PVGen_meteorological.zip'
assert sha(inv)==m['sha256'] and sha(inv,'md5')==m['md5']
assert sha(met,"md5")=="7c20c037074734f426d79a4e3f0db0bf"
audit=[];days=[];states=[]
with zipfile.ZipFile(inv) as zi,zipfile.ZipFile(met) as zm:
 ims={Path(x).stem:x for x in zi.namelist() if x.endswith('.csv')};mms={Path(x).stem:x for x in zm.namelist() if x.endswith('.csv')}
 assert ims.keys()==mms.keys() and len(ims)==51
 for site in sorted(ims):
  a=read(zi,ims[site],['datetime','ps_id','inverter_id']+field(A)+field(D),['inverter_id'])
  w=read(zm,mms[site],['datetime','ps_id']+field(T),[])
  assert a.ps_id.iloc[0]==site==w.ps_id.iloc[0]
  ids=sorted(a.inverter_id.dropna().unique());r0=dict(site=site,role=role(site),raw_inverter=len(a),raw_weather=len(w),n_inverters=len(ids),missing_inv_fields='|'.join(a.attrs['absent_fields']),missing_met_fields='|'.join(w.attrs['absent_fields']),dc_finite_all=counts(np.isfinite(a[D])),ac_finite_all=counts(np.isfinite(a[A])),dc_explicit_false_all=counts(flag(a['interpolated_keys_'+D])[1]),ac_explicit_false_all=counts(flag(a['interpolated_keys_'+A])[1]))
  if len(ids)<2:audit.append(r0|dict(mode='none',reason='less_than_two_inverters'));continue
  a=a[a.inverter_id.isin(ids[:2])]
  start=a.timestamp.min().normalize();end=a.timestamp.max().normalize()+pd.Timedelta(days=1);span=(end-start).days
  cut1=start+pd.Timedelta(days=int(.5*span));cut2=start+pd.Timedelta(days=int(.7*span))
  r0.update(id1=str(ids[0]),id2=str(ids[1]),start=str(start.date()),fit_end=str(cut1.date()),cal_end=str(cut2.date()),end_exclusive=str(end.date()))
  for mode in (['primary','all_finite'] if '--dc-only' in sys.argv else ['primary','strict','all_finite']):
   q=[]
   for i in ids[:2]:
    v=a[a.inverter_id==i].set_index('timestamp');ac,acok=qualified(v,A,mode);dc,dcok=qualified(v,D,mode)
    q.append(pd.DataFrame(dict(ac=ac,dc=dc,acok=acok,dcok=dcok),index=v.index))
   g=q[0].join(q[1],how='inner',lsuffix='1',rsuffix='2')
   # Baseline scale exclusively from DC input and early timestamps, no AC/temperature/outcome.
   dcok=g.dcok1&g.dcok2&(g.dc1>0)&(g.dc2>0);scale=(g.loc[dcok&(g.index<cut1),'dc1']+g.loc[dcok&(g.index<cut1),'dc2']).quantile(.95)
   ww=w.set_index('timestamp');temp,tempok=qualified(ww,T,mode)
   g=g.join(pd.DataFrame(dict(temp=temp,tempok=tempok),index=ww.index),how='left')
   incoming=dcok if '--dc-only' in sys.argv else dcok&g.tempok.eq(True)
   acok=g.acok1&g.acok2
   rec=r0|dict(mode=mode,common=len(g),dc_gate=counts(dcok),weather_gate=counts(incoming),valid_ac_on_input=counts(incoming&acok),scale_w=None if not np.isfinite(scale) else float(scale))
   if not np.isfinite(scale) or scale<=0:
    audit.append(rec|dict(reason='no_fit_span_dc_scale',input_days=0,evaluable_days=0));continue
   t=g.loc[incoming,['ac1','ac2','dc1','dc2','temp']].copy()
   t['outcome_ok']=acok.loc[t.index]
   t['date']=t.index.strftime('%Y-%m-%d')
   t['load']=np.digitize((t.dc1+t.dc2)/scale,[.2,.5])
   t['thermal']=-1 if '--dc-only' in sys.argv else (t.temp>=20).astype('int8')
   # Outcome availability adjudicated separately; no AC magnitude determines gate.
   t['dc_total']=t.dc1+t.dc2;t['n']=1
   d=t.groupby('date').agg(slots=('n','sum'),dc=('dc_total','sum'),valid_ac=('outcome_ok','sum'))
   d['input_eligible']=(d.slots>=4)&(d.dc*.25>=.1*scale)
   d['outcome_available']=d.input_eligible&(d.valid_ac==d.slots)
   d=d.reindex(pd.date_range(start,end-pd.Timedelta(days=1),freq='D').strftime('%Y-%m-%d'))
   d.index.name='day'
   for c in ['slots','dc','valid_ac']:d[c]=d[c].fillna(0)
   for c in ['input_eligible','outcome_available']:d[c]=d[c].eq(True)
   d['site']=site;d['role']=role(site);d['mode']=mode;d['split']=np.where(d.index<str(cut1.date()),'fit',np.where(d.index<str(cut2.date()),'cal','test'))
   d['reason']=np.where(~d.input_eligible,'insufficient_input',np.where(~d.outcome_available,'missing_or_unqualified_ac','evaluable'))
   days.append(d.reset_index())
   elig=d.index[d.outcome_available]; v=t[t.date.isin(elig)].copy()
   if len(v):
    # Use rounded W-slot sums for exact rational compatibility; scaling common factor cancels.
    st=v.groupby(['date','load','thermal']).agg(dc1=('dc1','sum'),ac1=('ac1','sum'),dc2=('dc2','sum'),ac2=('ac2','sum'),slots=('n','sum')).reset_index().rename(columns={'date':'day'})
    for c in ['dc1','ac1','dc2','ac2']:st[c]=st[c].mul(1000).round().astype('int64')
    st['site']=site;st['role']=role(site);st['mode']=mode;st['split']=np.where(st.day<str(cut1.date()),'fit',np.where(st.day<str(cut2.date()),'cal','test'))
    states.append(st)
    dd=st.groupby('day')[['dc1','dc2','ac1','ac2']].sum();ratio=(dd.ac1+dd.ac2)/(dd.dc1+dd.dc2)
    rec.update(ratio_below0=counts(ratio<0),ratio_above1=counts(ratio>1))
   rec.update(reason='ok',input_days=counts(d.input_eligible),evaluable_days=counts(d.outcome_available),fit_days=counts(d.outcome_available&(d.split=='fit')),cal_days=counts(d.outcome_available&(d.split=='cal')),test_days=counts(d.outcome_available&(d.split=='test')))
   audit.append(rec)
  print(site,role(site),r0['raw_inverter'],'primary',audit[-2 if '--dc-only' in sys.argv else -3].get('evaluable_days'),flush=True)
pd.DataFrame(audit).to_csv(OUT/'brazil_source_audit.csv',index=False)
pd.concat(days,ignore_index=True).to_csv(OUT/'brazil_daily_eligibility.csv',index=False)
pd.concat(states,ignore_index=True).to_csv(OUT/'brazil_daily_states.csv',index=False)
(OUT/'brazil_source_manifest.json').write_text(json.dumps(dict(dataset='BR-PVGen v2',doi='10.5281/zenodo.23739670',inverter_sha256=sha(inv),inverter_md5=sha(inv,'md5'),weather_sha256=sha(met),raw_inverter=sum(r['raw_inverter'] for r in audit if r['mode']=='primary'),raw_weather=sum(r['raw_weather'] for r in audit if r['mode']=='primary'),sites=len(ims),raw_not_redistributed=True,rounding='integer milliwatt-slot sums; common duration cancels'),indent=2))
