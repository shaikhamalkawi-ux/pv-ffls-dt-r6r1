"""R12: reproduce both public-source La Réunion tutorials using Python stdlib."""
import json
from pathlib import Path
from fractions import Fraction as F
from erir import Q, relative_box, solve, oracle, classify
HERE=Path(__file__).resolve().parent

def evaluate(fixture):
    r=fixture['budget']; delta=F(fixture['radius'])
    V=[tuple(map(F,v)) for v in fixture['vertices']]
    cal={mode:[tuple(map(F,z)) for z in data] for mode,data in fixture['calibration'].items()}
    models={'frozen':(F(0),F(0),0)}
    for mode in ('point','guaranteed'):
        z=solve(cal[mode],r); assert z[:2]==oracle(cal[mode],r)
        models[mode]=z
    out={'version':fixture['version'],'budget':r,'radius':str(delta),'calibration_end':fixture['source']['calibration_end'],'n_calibration':len(cal['guaranteed']),'models':{k:{'shift':str(s),'dilation':str(w),'retained':n} for k,(s,w,n) in models.items()},'cases':[]}
    W=F(fixture['threshold_width_cap_pp'])/100
    for c in fixture['cases']:
        assert c['date']>fixture['source']['calibration_end']
        d1,a1,d2,a2=[F(c['sums'][k]) for k in ('dc1','ac1','dc2','ac2')]
        p=d1/(d1+d2); y=(a1+a2)/(d1+d2)
        vals=[p*u+(1-p)*v for u,v in V]; L,U=min(vals),max(vals)
        P,G=relative_box(d1,a1,d2,a2,delta,V)
        assert [p,y,L,U]==list(map(F,(c['p'],c['y'],c['L'],c['U'])))
        assert P==tuple(map(F,c['P'])) and G==tuple(map(F,c['G']))
        methods=[]
        for method,(s,w,n) in models.items():
            l=L+s-w; u=U+s+w
            methods.append({'method':method,'lower':str(l),'upper':str(u),'covered':l<=y<=u,'status':classify(P,G,s,w),'width_pp':str(100*(u-l)), 'passes_width_cap':u-l<=W})
        out['cases'].append({'id':c['id'],'date':c['date'],'label':c['label'],'slots':c['slots'],'sums':c['sums'],'p':str(p),'y':str(y),'L':str(L),'U':str(U),'P':list(map(str,P)),'G':list(map(str,G)),'methods':methods})
    return out

if __name__=='__main__':
    fixture=json.loads((HERE/'worked_examples_fixture.json').read_text())
    out=evaluate(fixture)
    print(json.dumps(out,indent=2))
