"""Independent stdlib source replay on 4 fixed calendar dates x 11 pairs.
Direct raw row parsing, distinct from pandas/chunk intake. No full re-run."""
import csv,math,json,sys
from collections import Counter,defaultdict
from pathlib import Path
from datetime import datetime
from statistics import fmean
def main(raw,out):
 out=Path(out);m=json.load(open(out/'source_manifest.json'));dates={'2019-03-15','2020-06-15','2021-12-15','2023-06-15'}
 raw_rows=[]
 with open(raw,newline='') as f:
  hdr=next(csv.reader(f));idx={c:i for i,c in enumerate(hdr)}
  for line in f:
   if line[:10] not in dates:continue
   row=next(csv.reader([line]));clock=datetime.fromisoformat(row[0])
   if clock.minute%15==0 and clock.second==0 and clock.microsecond==0:raw_rows.append(row)
 count=Counter(r[0] for r in raw_rows);raw_rows=[r for r in raw_rows if count[r[0]]==1]
 daily={(z['site'],z['day']):z for z in csv.DictReader(open(out/'daily.csv'))}
 result=[];actual=0
 def f(x):
  try:return float(x)
  except ValueError:return float('nan')
 for i,j in m['pairs']:
  site=f'CA_{i:02d}_{j:02d}';ks=[idx[c] for n in (i,j) for c in m['mapping'][str(n)]]
  valid=defaultdict(list)
  for row in raw_rows:
   c,v,a,C,V,A=[f(row[k]) for k in ks];d=c*v/1000;D=C*V/1000
   if all(math.isfinite(x) and x>0 for x in (c,v,C,V)) and math.isfinite(d) and math.isfinite(D) and d>.5 and D>.5:
    valid[row[0][:10]].append((d,a,D,A))
  for day in sorted(dates):
   z=valid[day];eligible=len(z)>=4 and all(math.isfinite(t[1]) and math.isfinite(t[3]) for t in z)
   actual+=eligible;d=daily.get((site,day));assert bool(d)==eligible,(site,day,len(z),d)
   if eligible:
    assert int(d['slots'])==len(z)
    for k,v in zip(['dc1','ac1','dc2','ac2'],[math.fsum(r[h] for r in z) for h in range(4)]):
     assert math.isclose(float(d[k]),v,rel_tol=1e-12,abs_tol=1e-9)
   result.append(dict(pair=site,day=day,dc_supported=len(z),admitted=eligible,verified=True))
 with open(out/'raw_sample_check.csv','w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(result[0]));w.writeheader();w.writerows(result)
 print('Independent raw sample',len(result),'pair-days;',actual,'admitted; all match.')
if __name__=='__main__':main(*sys.argv[1:])
