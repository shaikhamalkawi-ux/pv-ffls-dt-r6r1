from pathlib import Path
import json,numpy as np,pandas as pd
from erir import Q,relative_box,oracle,solve
from verify_erir import lp_oracle
from transport import vertices
P=Path(__file__).resolve().parents[1]
V=tuple(tuple(Q(x) for x in v) for v in json.loads((P/'inputs'/'frozen_vertices.json').read_text()))
g=pd.read_csv(P/'inputs'/'portugal_daily.csv');z=pd.read_csv(P/'results'/'portugal_certificates.csv')
D={}
for i,x in g.iterrows():
    for d in (.0025,.005,.01):
        D[(x.site,x.day,d)]=relative_box(x.dc1,x.ac1,x.dc2,x.ac2,d,V)
checks=0;maximum=0
for a in z.itertuples():
    c=g[(g.site==a.site)&(g.day>=a.first)&(g.day<=a.last)]
    assert len(c)==28 and a.last<a.test_start
    for k in [0,1]:
        I=[D[(x.site,x.day,a.delta)][k] for x in c.itertuples()]
        s,w=oracle(I,1)
        if k==0: ss,ww,kept=a.possible_shift,a.possible_dilation,a.possible_retained
        else:ss,ww,kept=a.guaranteed_shift,a.guaranteed_dilation,a.guaranteed_retained
        err=max(abs(float(s)-ss),abs(float(w)-ww));maximum=max(maximum,err)
        assert err<1e-10 and sum(x-w<=s<=b+w for x,b in I)==kept
        checks+=1
actual_lp=0;lpmax=0
for _,c in g.groupby('site'):
    for x in c.iloc[[0,len(c)//2,-1]].itertuples():
        for e in [.0025,.005,.01]:
            def R(x):x=Q(x);return x-Q(e)*abs(x),x+Q(e)*abs(x)
            a,b=R(x.ac1);c1,d=R(x.ac2)
            ex=D[(x.site,x.day,e)];nu=lp_oracle(R(x.dc1),R(x.dc2),(a+c1,b+d),V)
            err=max(abs(float(a)-b) for a,b in zip(ex[0]+ex[1],nu));lpmax=max(lpmax,err);assert err<1e-8
            actual_lp+=1
l=pd.read_csv(P/'results'/'portugal_ledger.csv.gz');err=np.abs(l.score-(l.hi-l.lo+20*np.maximum(l.lo-l.y,0)+20*np.maximum(l.y-l.hi,0))).max()
assert err<1e-9 and (l.commission_end<l.day).all() and (l.lo<=l.hi).all()
assert (l['covered']==((l.lo<=l.y)&(l.y<=l.hi))).mean()>.999
q=dict(observed_subset_oracle_checks=checks,max_csv_endpoint_error=maximum,observed_lp_boxes=actual_lp,max_actual_lp_discrepancy=lpmax,score_rows=len(l),max_score_error=err,all_strict_temporal=True)
(P/'results'/'actual_qa.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
