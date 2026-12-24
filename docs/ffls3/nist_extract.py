"""Rebuild NIST paired minute summaries from the four published 1-minute annual ZIPs.
Run: python nist_extract.py ../sources (filenames below); no counter or gap repair.
"""
import sys,zipfile,hashlib,json,calendar
from pathlib import Path
import pandas as pd
import numpy as np
LOCKS={
'canopy15':(65593584,'67d707b38f701debf3bec20d6d47bf214a07f77a2ba836181aa41747c57bff79',525600),
'ground15':(56758477,'b8d2ed17f796987dd5e7f3d67681263e017b7371fa8564b90890dd11eb6e5102',525588),
'canopy16':(67521467,'c6042e9da4864a29b6506e138e13d72b959445b22e5f3db91ab0ec0dd54231c4',527040),
'ground16':(61320076,'f12498294ad3bec41150a9263ac28344563bc24896d907a8b05576d18ae1abf8',527040)}
COL=['TIMESTAMP','InvPDC_kW_Avg','InvPAC_kW_Avg']
def read(path,key):
    size,sha,rows=LOCKS[key]; assert path.stat().st_size==size
    h=hashlib.sha256();
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    assert h.hexdigest()==sha
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        frames=[pd.read_csv(z.open(n),usecols=COL) for n in z.namelist() if n.endswith('.csv')]
    a=pd.concat(frames,ignore_index=True); assert len(a)==rows
    # Native timestamps fixed UTC-05:00; verify all labels, not just the endpoints.
    assert a.TIMESTAMP.astype(str).str.endswith('-05:00').all()
    t=pd.to_datetime(a.pop('TIMESTAMP'),format='mixed',utc=True).dt.tz_convert('Etc/GMT+5')
    assert t.is_unique and (t.dt.second==0).all() and (t.dt.microsecond==0).all()
    assert (t.dt.year==int('20'+key[-2:])).all()
    a.index=pd.DatetimeIndex(t);a=a.rename(columns={'InvPDC_kW_Avg':'dc','InvPAC_kW_Avg':'ac'});return a[['dc','ac']].sort_index()
def extract(src,out):
    all_daily=[];qa={}
    for yy in (15,16):
        c,g=[read(src/(k+str(yy)+'.zip'),k+str(yy)) for k in ('canopy','ground')]
        a=c.join(g,how='inner',lsuffix='_c',rsuffix='_g');a=a[['dc_c','ac_c','dc_g','ac_g']]; a=a.apply(pd.to_numeric,errors='coerce')
        finite=np.isfinite(a).all(axis=1)
        gate=finite & (a.ac_c>=5)&(a.ac_g>=5)&(a.dc_c>=0)&(a.dc_g>=0)&(a<=520).all(axis=1)
        # Do not filter by efficiency; plant outages/nonoperating minutes outside the estimand.
        q=a.loc[gate].copy();dates=a.index.strftime('%Y-%m-%d');d=q.groupby(q.index.strftime('%Y-%m-%d')).sum();d['minutes']=q.groupby(q.index.strftime('%Y-%m-%d')).size()
        days=pd.date_range(f'20{yy}-01-01',f'20{yy}-12-31').strftime('%Y-%m-%d');d=d.reindex(days,fill_value=0);d['common_labels']=a.groupby(dates).size().reindex(days,fill_value=0);d['finite_labels']=a.loc[finite].groupby(a.loc[finite].index.strftime('%Y-%m-%d')).size().reindex(days,fill_value=0);d['qualified']=d.minutes>=60
        # Store sums of kW-minute, integer rounding to micro-kW-minute for rational replay.
        for col in ('dc_c','ac_c','dc_g','ac_g'):d[col]=np.rint(d[col]*1e6).astype('int64')
        d.index.name='day';all_daily.append(d)
        qa[str(2000+yy)]={'canopy_rows':len(c),'ground_rows':len(g),'common_labels':len(a),'finite_labels':int(finite.sum()),'operating_labels':int(gate.sum()),'qualified_days':int(d.qualified.sum()),'retained_operating_labels':int(d.loc[d.qualified,'minutes'].sum()),'nonqualified_days':int((~d.qualified).sum())}
    d=pd.concat(all_daily);d.to_csv(out/'nist_daily.csv')
    cols=['dc_c','ac_c','dc_g','ac_g','minutes']; m=d.loc[d.qualified,cols].groupby(d.loc[d.qualified].index.str[:7]).sum();m['days']=d.loc[d.qualified].groupby(d.loc[d.qualified].index.str[:7]).size();m=m.reindex([f'{y}-{i:02}' for y in [2015,2016] for i in range(1,13)],fill_value=0);m.index.name='month';m['qualified']=m.days>=5;m.to_csv(out/'nist_monthly.csv')
    (out/'nist_intake.json').write_text(json.dumps({'source_sha256':{k:v[1] for k,v in LOCKS.items()},'years':qa},indent=2)+'\n');print(json.dumps(qa,indent=2));print(m)
if __name__=='__main__':extract(Path(sys.argv[1] if len(sys.argv)>1 else '../sources'),Path(__file__).resolve().parent)
