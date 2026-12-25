"""Download the declared 2013 Jan--June archive days of 1278, no response-based selection."""
from discover_pvdaq import B,P,listing,get
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,re,hashlib,time,sys
s=int(sys.argv[1]);year=sys.argv[2];months=range(int(sys.argv[3]),int(sys.argv[4])+1)
out=P/f'pvdaq_{s}';out.mkdir(exist_ok=True)
def l(m):return listing(f'pvdaq/csv/pvdata/system_id={s}/year={year}/month={m}/')
with ThreadPoolExecutor(6) as e: keys=sorted(sum(list(e.map(l,months)),[]))
print(s,'listed',len(keys),flush=True)
def fetch(x):
 k,n=x;f=out/k.split('/')[-1]
 for i in range(3):
  try:
   if not f.is_file() or f.stat().st_size!=n:
    b=get(k);assert len(b)==n;f.write_bytes(b)
   b=f.read_bytes();return dict(key=k,bytes=n,sha256=hashlib.sha256(b).hexdigest(),file=f.name)
  except Exception as exc:err=str(exc);time.sleep(1+i)
 return dict(key=k,error=err)
with ThreadPoolExecutor(24) as e:
 result=[]
 for z in e.map(fetch,keys):
  result.append(z)
  if len(result)%30==0:print(s,len(result),'/',len(keys),'fail',sum('error' in j for j in result),flush=True)
(out/'manifest.json').write_text(json.dumps(result,indent=2))
print(s,'complete',len(result),sum('error' in j for j in result),flush=True)
