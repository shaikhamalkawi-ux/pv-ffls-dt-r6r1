"""Independently aggregate rolling ledger and compare on identical dates."""
import sys,json,pandas as pd,numpy as np
from pathlib import Path
def run(rolling,static):
 p=Path(rolling);s=pd.read_csv(static);s=s[(s.k==28)&s.method.isin(['minimum_repair','local_loss','local_range'])]
 c=pd.read_csv(p/'rolling_certificates.csv');assert (c.cal_last<c.test_first).all()
 a=pd.read_csv(p/'rolling_ledger.csv');assert np.all(a.lo<=a.hi)
 assert ((a.lo<=a.y)&(a.y<=a.hi)).equals(a.covered)
 assert np.max(abs(a.interval_score-(a.hi-a.lo+20*np.maximum(0,np.maximum(a.lo-a.y,a.y-a.hi)))))<1e-12
 z=a.merge(s,on=['site','day','method'],suffixes=('_rolling','_static'),validate='one_to_one');assert len(z)==len(a)==len(s)
 assert np.max(abs(z.y_rolling-z.y_static))<1e-12
 z['year']=z.day.str[:4];z['delta_score']=z.interval_score_rolling-z.interval_score_static
 for key in ['site','year']:
  sm=z.groupby([key,'method']).agg(n=('covered_rolling','size'),rolling_coverage=('covered_rolling','mean'),static_coverage=('covered_static','mean'),rolling_width=('width_rolling','mean'),static_width=('width_static','mean'),rolling_score=('interval_score_rolling','mean'),static_score=('interval_score_static','mean'),delta_score=('delta_score','mean')).reset_index()
  sm.to_csv(p/f'rolling_{key}_comparison.csv',index=False)
  print(key,sm.groupby('method').agg(rolling_cov_min=('rolling_coverage','min'),rolling_cov_max=('rolling_coverage','max'),count_improved=('delta_score',lambda x:int((x<0).sum())),groups=('delta_score','size')).to_string())
 (p/'rolling_qa.json').write_text(json.dumps(dict(ledger_rows=len(a),monthly_certificates=len(c),same_test_rows=True,chronology=True,score_check=True),indent=2))
if __name__=='__main__':run(*sys.argv[1:])
