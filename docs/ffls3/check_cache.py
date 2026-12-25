import zipfile,pandas as pd, numpy as np
from pathlib import Path
names=['TIMESTAMP','InvPDC_kW_Avg','InvPAC_kW_Avg','AmbTemp_C_Avg']
count=0
for f in sorted(Path('cache').glob('*.csv')):
 d=pd.read_csv(f); assert d.TIMESTAMP.is_unique
 with zipfile.ZipFile(Path('../sources')/(f.stem+'.zip')) as z:
  members=[x for x in z.namelist() if x.endswith('.csv')]
  for i in (0,len(members)//2,len(members)-1):
   a=pd.read_csv(z.open(members[i]),usecols=names)[names]; b=d[d.TIMESTAMP.isin(a.TIMESTAMP)]
   x=a.set_index('TIMESTAMP').sort_index(); y=b.set_index('TIMESTAMP').sort_index()
   pd.testing.assert_frame_equal(x,y,check_dtype=False,check_exact=False,rtol=0,atol=0)
   count+=len(x)
 print(f.stem,len(d),'checked samples',flush=True)
print('independent name-based member checks:',count,'rows')
