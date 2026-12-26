"""Reproduce intake from author repository pinned commit. Requires network access.
No source raw files redistributed. Git object hash checked before parsing.
"""
import csv,hashlib,io,json,urllib.request,collections
from pathlib import Path
from decimal import Decimal
ROOT=Path(__file__).resolve().parents[1]
REF="02737cd20164421a848645b9b85f8c7e849f09fb"
BASE="https://raw.githubusercontent.com/ricardo1512/pv-digital-twin-classification-prediction/"+REF+"/"
def main():
    m=json.loads((ROOT/'inputs'/'portugal_source_manifest.json').read_text());out=[]
    for i in range(0,len(m),2):
        maps=[]
        for q in m[i:i+2]:
            raw=urllib.request.urlopen(BASE+q['path'],timeout=90).read()
            assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==q['sha']
            D={};rows=0
            for row in csv.DictReader(io.StringIO(raw.decode('utf-8'))):
                rows+=1
                try:
                    d,a=Decimal(row['mppt_power']),Decimal(row['active_power'])
                    if not (d.is_finite() and a.is_finite()):continue
                except Exception:continue
                t=row['collectTime'];assert t not in D;D[t]=(d,a)
            assert rows==q['rows'];maps.append(D)
        ra,rb=maps;parts=m[i]['path'].split('/')[-1].removesuffix('.csv').split('_')
        region='_'.join(parts[1:-1]);id1=parts[-1];id2=m[i+1]['path'].split('_')[-1].removesuffix('.csv')
        D=collections.defaultdict(lambda:[Decimal(0)]*4+[0,0])
        for t in sorted(ra.keys()&rb.keys()):
            d1,a1=ra[t];d2,a2=rb[t]
            if min(d1,d2)<Decimal('.2'):continue
            x=D[t[:10]]
            for j,v in enumerate((d1,a1,d2,a2)):x[j]+=v
            x[4]+=1;x[5]+=int(a1<0 or a2<0)
        for day,x in sorted(D.items()):
            if x[4]>=12:out.append([day,*[f'{v:.6f}' for v in x[:4]],x[4],f'PT-{region}-{id1}-{id2}',region,x[5]])
    p=ROOT/'inputs'/'portugal_daily_reproduced.csv'
    with p.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('day,dc1,ac1,dc2,ac2,slots,site,plant,negative_ac_slots'.split(','));w.writerows(out)
    # Compare the original binary-float sums rounded to micro-units vs independent Decimal.
    import pandas as pd,numpy as np
    target=ROOT/'inputs'/'portugal_daily.csv'
    if not target.exists():
        p.replace(target);print('Created',len(out),'daily records; source hashes verified');return
    orig=pd.read_csv(target);new=pd.read_csv(p)
    assert orig[['day','site','plant','slots','negative_ac_slots']].equals(new[['day','site','plant','slots','negative_ac_slots']])
    assert np.max(abs(orig[['dc1','ac1','dc2','ac2']]-new[['dc1','ac1','dc2','ac2']]).to_numpy())<=1.1e-6
    print('Reproduced',len(new),'daily records; source hashes verified')
if __name__=='__main__':main()
