"""Independent LP samples, ledger recomputation and shading invariance checks."""
from pathlib import Path
from fractions import Fraction as F
import json,random,numpy as np,pandas as pd
from erir import Q,relative_box
from verify_erir import lp_oracle
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results'
V=tuple(dict.fromkeys(tuple(Q(x) for x in v) for v in json.loads((ROOT/'inputs/frozen_vertices.json').read_text())))
def main():
    rng=random.Random(127);n=0;err=0.
    for name in ('day','window'):
        s=pd.read_csv(ROOT/'inputs'/f'reunion_{name}.csv')
        # Evenly spaced deterministic sample; includes both scales and labelled cases.
        ids=set(np.linspace(0,len(s)-1,30,dtype=int))
        for _,g in s.groupby('label'):ids.update(g.index[np.linspace(0,len(g)-1,min(3,len(g)),dtype=int)])
        for _,x in s.loc[sorted(ids)].iterrows():
            D=Q(x.dc1)+Q(x.dc2);d1,a1,d2,a2=[Q(x[c])/D for c in ('dc1','ac1','dc2','ac2')]
            for e in (F(1,200),):
                P,G=relative_box(d1,a1,d2,a2,e,V)
                z=lambda a:(a-e*abs(a),a+e*abs(a))
                A,B=z(a1),z(a2);lp=lp_oracle(z(d1),z(d2),(A[0]+B[0],A[1]+B[1]),V)
                d=max(abs(float(p)-q) for p,q in zip((*P,*G),lp));err=max(err,d);assert d<1e-8;n+=1
    for _ in range(500):
        k,l=rng.sample(V,2);t=F(rng.randrange(101),100);eta=[t*k[i]+(1-t)*l[i] for i in range(2)]
        d=[F(rng.randint(1,100),10) for _ in range(2)];scale=[F(rng.randint(1,100),100) for _ in range(2)]
        z=[c*v for c,v in zip(d,scale)];p=z[0]/sum(z);y=sum(a*b for a,b in zip(z,eta))/sum(z);r=[p*a+(1-p)*b for a,b in V]
        assert min(r)<=y<=max(r)
        # Uniform attenuation preserves both recorded p and y.
        z=[scale[0]*a for a in d];assert z[0]/sum(z)==d[0]/sum(d) and sum(a*b for a,b in zip(z,eta))/sum(z)==sum(a*b for a,b in zip(d,eta))/sum(d)
    p=pd.read_csv(OUT/'reunion_ledger.csv.gz')
    score=100*(p.u-p.l+20*np.maximum(p.l-p.y,0)+20*np.maximum(p.y-p.u,0))
    e=float(max(abs(score-p.score_pp)));assert e<1e-10
    assert (p.cal_end<p.day).all()
    assert not ((p.status=='guaranteed')&~p.covered&(np.maximum(p.l-p.y,p.y-p.u)>1e-10)).any()
    assert not ((p.status=='impossible')&p.covered&(np.minimum(p.y-p.l,p.u-p.y)>1e-10)).any()
    q=dict(lp_boxes=n,max_lp_error=err,exact_attenuation_checks=500,ledger_rows=len(p),max_score_error=e,temporal_leakage=0,status_consistency='PASS')
    (OUT/'reunion_verify.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
if __name__=='__main__':main()
