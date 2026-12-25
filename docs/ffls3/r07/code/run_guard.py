from pathlib import Path
import sys,pandas as pd
from transport import eval_source,vertices
from rolling import run
from run_r07 import split_loss,stats
root=Path(sys.argv[1]);p=root/'results/solarmagix_guard';g=pd.read_csv(p/'daily.csv');o=pd.read_csv(root/'results/solarmagix/daily.csv');z=g.drop(columns='split').merge(o[['site','day','split']],on=['site','day'],validate='one_to_one');assert len(z)==len(g)==len(o);z.to_csv(p/'daily.csv',index=False)
v=vertices(root/'release/brazil_fit_audit.json');eval_source(z,v,p);run(z,v,p);split_loss(z,v,p);stats(p,z)
