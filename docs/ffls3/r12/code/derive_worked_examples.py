"""Build minimal, public-source-derived R12 fixtures from the archived R11 inputs.

Usage: python derive_worked_examples.py /path/to/extracted/R11_archive
Only the two tutorial summaries and 28 signed calibration constraints are output.
No raw samples, private Drive identifiers, or complete R11 ledgers are published.
"""
import csv, gzip, json, sys, hashlib
from pathlib import Path
from fractions import Fraction as F
from erir import Q, relative_box, solve, oracle, classify

BASE = Path(sys.argv[1])
HERE = Path(__file__).resolve().parent
def rows(file):
    with file.open(newline='') as f: return list(csv.DictReader(f))
def hashfile(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
def exact(x): return str(x)
V = tuple(dict.fromkeys(tuple(Q(x) for x in v) for v in json.loads((BASE/'inputs/frozen_vertices.json').read_text())))
daily = sorted(rows(BASE/'inputs/reunion_day.csv'), key=lambda x:x['day'])
windows = sorted(rows(BASE/'inputs/reunion_window.csv'), key=lambda x:x['window'])
cal = daily[:28]
d0 = daily[28]
h0 = next(x for x in windows if x['day'] > cal[-1]['day'] and x['label']=='all shaded')
delta=F(1,200); budget=1
def box(row,d):
    return relative_box(row['dc1'],row['ac1'],row['dc2'],row['ac2'],d,V)
cal_g=[box(row,delta)[1] for row in cal]
cal_pt=[box(row,F(0))[1] for row in cal]
s,w,kept=solve(cal_g,budget)
ps,pw,pk=solve(cal_pt,budget)
assert (s,w)==oracle(cal_g,budget)
assert (ps,pw)==oracle(cal_pt,budget)
assert cal[-1]['day']<'2021-11-17'==d0['day'] and h0['window']=='2022-02-08 11:30'
arch=json.loads((BASE/'results/reunion_qa.json').read_text())['fixed_parameters']
for label,tuple_ in [('G0.005',(s,w,kept)),('point',(ps,pw,pk))]:
    assert max(abs(float(x)-y) for x,y in zip(tuple_,arch[label]))<1e-14
cases=[]
for key,row in [('first_test_day',d0),('first_fully_shaded_window',h0)]:
    d1,a1,d2,a2=[Q(row[k]) for k in ('dc1','ac1','dc2','ac2')]
    p=d1/(d1+d2);y=(a1+a2)/(d1+d2)
    vals=[p*u+(1-p)*v for u,v in V];L,U=min(vals),max(vals)
    P,G=box(row,delta)
    cases.append(dict(id=key,date=row.get('window',row['day']),label=row['label'],slots=int(row['slots']),
      sums={k:row[k] for k in ('dc1','ac1','dc2','ac2')},
      p=exact(p),y=exact(y),L=exact(L),U=exact(U),P=list(map(exact,P)),G=list(map(exact,G))))
fixture=dict(version='R12',source={'dataset_doi':'10.5281/zenodo.7828879','article_doi':'10.1016/j.dib.2022.108723','data_license':'CC BY 4.0','selection':'First eligible test day after the fixed 28-day commissioning; first post-commissioning half-hour with all recorded shading codes nonzero. Selection uses time and recorded label only, not scores or method outputs.','units':'Sums of power proxies on matched supported samples; not integrated energy.','calibration_start':cal[0]['day'],'calibration_end':cal[-1]['day']},radius=exact(delta),budget=budget,threshold_width_cap_pp='3',vertices=[list(map(exact,v)) for v in V],calibration={'point':[list(map(exact,q)) for q in cal_pt],'guaranteed':[list(map(exact,q)) for q in cal_g]},cases=cases)
(HERE/'worked_examples_fixture.json').write_text(json.dumps(fixture,indent=2,ensure_ascii=False)+'\n')
# Compare each selected method against the old ledger, before printing new results.
with gzip.open(BASE/'results/reunion_ledger.csv.gz','rt',newline='') as f: 
    ledger={(z['scale'],z['mode'],z['window'],z['method']):z for z in csv.DictReader(f)}
checks=[]
for c in cases:
    scale,mode=('day','fixed') if c['id']=='first_test_day' else ('30min','fixed cross-scale')
    L,U,y=map(F,(c['L'],c['U'],c['y']))
    P,G=tuple(map(F,c['P'])),tuple(map(F,c['G']))
    for name,a,b,k in [('frozen',F(0),F(0),0),('point',ps,pw,pk),('G0.005',s,w,kept)]:
        old=ledger[(scale,mode,c['date'],name)]
        lo=L+a-b;hi=U+a+b;stat=classify(P,G,a,b)
        diffs={n:abs(float(v)-float(old[n])) for n,v in [('y',y),('l',lo),('u',hi),('width_pp',100*(hi-lo))]}
        assert max(diffs.values())<1e-11 and stat==old['status'] and (lo<=y<=hi)==(old['covered']=='True')
        checks.append({'case':c['id'],'method':name,'max_numeric_abs_error':max(diffs.values()),'status':stat,'status_matches':True,'nominal_coverage_matches':True})
qa=dict(input_sha256={name:hashfile(BASE/name) for name in ['inputs/reunion_day.csv','inputs/reunion_window.csv','inputs/frozen_vertices.json','results/reunion_ledger.csv.gz','results/reunion_qa.json']},exact_calibration_oracle_checks=2,archive_calibration_matches=2,archive_test_method_matches=len(checks),checks=checks)
(HERE/'worked_examples_provenance_qa.json').write_text(json.dumps(qa,indent=2)+'\n')
print(json.dumps(qa,indent=2))
