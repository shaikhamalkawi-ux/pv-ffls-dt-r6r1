"""La Reunion Zenodo 7828879; reconstruct exact original bytes and reproduce paired aggregates.
Copyright CC0 code; third-party data not distributed. Provide the original CSVs or 25 user-created gzip parts."""
import argparse, hashlib, gzip, json, shutil
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
M=json.loads((ROOT/'inputs/reunion_source_manifest.json').read_text())
def dig(path):
    a,b=hashlib.md5(),hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''): a.update(block); b.update(block)
    return dict(bytes=path.stat().st_size,md5=a.hexdigest(),sha256=b.hexdigest())
def reconstruct(raw):
    for name,meta in M['sources'].items():
        fn=raw/name
        if fn.exists():
            assert dig(fn)==meta['original'],name
            continue
        with fn.open('wb') as out:
            header=None
            for p in meta['parts']:
                file=raw/'RUN_parts'/p['name']; assert dig(file)==p['compressed'],file
                with gzip.open(file,'rb') as f:
                    h=f.readline()
                    if header is None: header=h;out.write(h)
                    else: assert h==header
                    shutil.copyfileobj(f,out)
        assert dig(fn)==meta['original'],name
    return {n:dig(raw/n) for n in M['sources']}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--raw',type=Path,default=ROOT/'raw');a=ap.parse_args()
    hashes=reconstruct(a.raw)
    from collections import Counter
    from itertools import zip_longest
    names=list(M['sources'])
    readers=[pd.read_csv(a.raw/n,usecols=['time','Ia','Va','Pg']+(['Fault'] if i==0 else []),chunksize=150000) for i,n in enumerate(names)]
    rows=finite_total=kept=negative=0; raw_codes=Counter();eligible_codes=Counter();chunks=[];times=[];start=end=None
    cols=['dc1','ac1','dc2','ac2','slots','shaded','known','negative']
    for u,v in zip_longest(*readers):
        assert u is not None and v is not None and len(u)==len(v) and np.array_equal(u.time.to_numpy(),v.time.to_numpy()), "Timestamp alignment failed"
        rows+=len(u)
        tt=u.time.str[:19].to_numpy(dtype='datetime64[s]');times.append(tt)
        assert u.time.str.endswith('+04:00').all()
        start=str(u.time.min()) if start is None else min(start,str(u.time.min()));end=str(u.time.max()) if end is None else max(end,str(u.time.max()))
        raw_codes.update({str(k):int(n) for k,n in u.Fault.value_counts(dropna=False).items()})
        A=u[['Ia','Va','Pg']].to_numpy();B=v[['Ia','Va','Pg']].to_numpy()
        finite=np.isfinite(A).all(1)&np.isfinite(B).all(1);finite_total+=int(finite.sum())
        d1=A[:,0]*A[:,1]/1000;d2=B[:,0]*B[:,1]/1000
        keep=finite&(d1>=.2)&(d2>=.2)&(A[:,0]>0)&(A[:,1]>0)&(B[:,0]>0)&(B[:,1]>0)
        z=pd.DataFrame(dict(time=u.time.to_numpy()[keep],Fault=u.Fault.to_numpy()[keep],dc1=d1[keep],ac1=A[keep,2]/1000,dc2=d2[keep],ac2=B[keep,2]/1000))
        kept+=len(z);eligible_codes.update({str(k):int(n) for k,n in z.Fault.value_counts(dropna=False).items()})
        z['day']=z.time.str[:10]; z['window']=z.time.str[:13]+':'+np.where(z.time.str[14:16]<'30','00','30')
        z['slots']=1; z['shaded']=z.Fault.notna()&(z.Fault!=0);z['known']=z.Fault.notna();z['negative']=(z.ac1<0)|(z.ac2<0)
        negative+=int(z.negative.sum());chunks.append(z.groupby('window')[cols].sum().reset_index())
        print('Checked rows',rows,flush=True)
    assert rows==M['sources'][names[0]]['data_rows']==M['sources'][names[1]]['data_rows']
    assert len(np.unique(np.concatenate(times)))==rows
    z=pd.concat(chunks).groupby('window')[cols].sum().reset_index()
    z['day']=z.window.str[:10]
    def agg(key,minimum):
        u=z.groupby(key)[cols].sum().reset_index()
        u=u[u.slots>=minimum].copy()
        if key=='window':u['day']=u.window.str[:10]
        # decimal serialization only once; exact solver uses these decimal inputs.
        for c in ('dc1','ac1','dc2','ac2'):u[c]=u[c].round(8)
        u['label']=np.select([u.known!=u.slots,u.shaded==0,u.shaded==u.slots],['unknown','no imposed shading','all shaded'],default='mixed')
        u.to_csv(ROOT/'inputs'/f'reunion_{key}.csv',index=False)
        return u
    d=agg('day',600);w=agg('window',120)
    q=dict(hashes=hashes,source_rows=[rows,rows],paired=rows,finite_channels=finite_total,eligible_slots=kept,start=start,end=end,negative_ac_slots=negative,all_codes=dict(raw_codes),eligible_codes=dict(eligible_codes),daily=len(d),windows=len(w),daily_shaded_counts=d.label.value_counts().to_dict(),window_shaded_counts=w.label.value_counts().to_dict())
    (ROOT/'results/reunion_intake.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
if __name__=='__main__':main()
