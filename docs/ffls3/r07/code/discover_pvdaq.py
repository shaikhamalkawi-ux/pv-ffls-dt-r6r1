import urllib.request,urllib.parse,xml.etree.ElementTree as ET,concurrent.futures,json,pathlib
B='https://oedi-data-lake.s3.amazonaws.com'; P=pathlib.Path('R07/raw')
def get(key):return urllib.request.urlopen(B+'/'+key,timeout=40).read()
def listing(prefix,n=1000):
 u=B+'?'+urllib.parse.urlencode({'list-type':2,'prefix':prefix,'max-keys':n})
 r=ET.fromstring(urllib.request.urlopen(u,timeout=45).read());return [(x.find('{*}Key').text,int(x.find('{*}Size').text)) for x in r.findall('{*}Contents')]
def inspect(s):
 try:
  m=get(f'pvdaq/csv/system_metadata/{s}_system_metadata.json');(P/f'{s}_metadata.json').write_bytes(m);j=json.loads(m)
  k=listing(f'pvdaq/csv/pvdata/system_id={s}/',3);print(s,len(j.get('Inverters',{})),k,flush=True)
  v=get(k[0][0]);(P/f'{s}_sample.csv').write_bytes(v);print(s,v.splitlines()[0].decode(),flush=True)
 except Exception as e:print(s,repr(e),flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(8) as ex:list(ex.map(inspect,[1200,1368,1369,1305,1306,1308,1283,1276]))
