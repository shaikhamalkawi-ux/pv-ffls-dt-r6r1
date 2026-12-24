"""Exact compatible-set geometry and independent HiGHS LP oracle.
Run after nist_extract.py, or against the included derived source CSVs.
"""
from fractions import Fraction as F
from itertools import product,combinations
from statistics import mean,median
from pathlib import Path
import csv,json
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parent
R=F('0.0025');HS=[F(x) for x in ('0.001','0.0025','0.005','0.01','0.02')];TH=F('.90')
def load(name,key):
    out=[]
    with (ROOT/name).open() as f:
        for d in csv.DictReader(f):
            if d['qualified']!='True':continue
            dc1,ac1,dc2,ac2=[int(d[x]) for x in ('dc_c','ac_c','dc_g','ac_g')];D=dc1+dc2
            assert min(dc1,dc2)>0
            out.append((d[key],F(dc1,D),F(ac1+ac2,D),F(ac1,dc1),F(ac2,dc2)))
    return out
def constraints(data,r,h,sgn):
    # A*u+B*s <= C; branch sgn=+1 means u>=s.
    box=[(-1,0,0),(0,-1,0),(1,0,1),(0,1,1),(-sgn,sgn,0)]
    for _,p,b,*_ in data:
        l=max(F(0),p-r);v=min(F(1),p+r);low,high=(l,v) if sgn==1 else (v,l)
        box.extend([(low,1-low,b+h),(-high,high-1,-(b-h))])
    return [(F(a),F(b),F(c)) for a,b,c in box]
def clip(poly,abc):
    if not poly:return []
    a,b,c=abc
    def f(t):return a*t[0]+b*t[1]-c
    out=[]
    for x,y in zip(poly,poly[1:]+poly[:1]):
        A,B=f(x),f(y)
        if A<=0:out.append(x)
        if (A<0<B) or (B<0<A):
            t=A/(A-B);out.append(tuple(i+t*(j-i) for i,j in zip(x,y)))
    return list(dict.fromkeys(out))
def regions(data,r,h):
    result=[]
    for sign in (1,-1):
        abc=constraints(data,r,h,sign);p=[(F(0),F(0)),(F(1),F(0)),(F(1),F(1)),(F(0),F(1))]
        for row in abc:p=clip(p,row)
        for u,s in p:assert all(a*u+b*s<=c for a,b,c in abc)
        result.append((sign,p,abc))
    return result
def limits(reg,z):
    vals=[z*u+(1-z)*s for _,p,_ in reg for u,s in p]
    return (min(vals),max(vals)) if vals else None
def marginal(reg,z):
    u=limits(reg,F(1));s=limits(reg,F(0));return (z*u[0]+(1-z)*s[0],z*u[1]+(1-z)*s[1]) if u else None
def oracle(reg,z):
    # Independently optimize each sign branch, including infeasible status.
    vals=[];checks=0
    for _,p,abc in reg:
        for sense in (1,-1):
            q=linprog([float(z)*sense,float(1-z)*sense],A_ub=[[float(a),float(b)] for a,b,c in abc],b_ub=[float(c) for a,b,c in abc],bounds=[(None,None)]*2,method='highs')
            if p:
                assert q.success,(q.message,z);v=[z*u+(1-z)*s for u,s in p];expected=min(v) if sense==1 else max(v);assert abs(q.fun*sense-float(expected))<2e-7;vals.append(q.fun*sense)
            else:assert q.status==2,q.message
            checks+=1
    return checks
def state(t):return 'ABOVE' if t[0]>TH else 'BELOW' if t[1]<TH else 'UNRESOLVED'
def fl(t):return [float(x) for x in t] if t is not None else None
def main():
    M=load('nist_monthly.csv','month');D=load('nist_daily.csv','day');train=[x for x in M if x[0].startswith('2015')];test=[x for x in M if x[0].startswith('2016')];daily=[x for x in D if x[0].startswith('2016')];ref=mean(x[1] for x in train);checks=0;log=[];rows=[]
    print('training months',len(train),'test',len(test),'daily test',len(daily),'support',float(min(x[1] for x in train)),float(max(x[1] for x in train)))
    for h in HS:
        reg=regions(train,R,h); checks+=sum(oracle(reg,z) for z in (0,1,ref));j=limits(reg,ref);H=marginal(reg,ref)
        row={'h':float(h),'vertices':[len(p) for _,p,_ in reg],'J':fl(j),'H':fl(H),'u':fl(limits(reg,F(1))),'s':fl(limits(reg,F(0)))}
        for key,hold in [('monthly',test),('daily',daily)]:
            if j:
                rec=[]
                for label,p,b,u,s in hold:
                    jj=limits(reg,p);hh=marginal(reg,p);assert hh[0]<=jj[0]<=jj[1]<=hh[1];checks+=oracle(reg,p) if key=='monthly' else 0
                    rec.append((label,p,b,u,s,jj,hh));rows.append({'h':float(h),'scale':key,'label':label,'p':float(p),'b':float(b),'u_obs':float(u),'s_obs':float(s),'J_lo':float(jj[0]),'J_hi':float(jj[1]),'H_lo':float(hh[0]),'H_hi':float(hh[1]),'J_state':state(jj),'H_state':state(hh)})
                U=limits(reg,F(1));S=limits(reg,F(0));row[key]={'n':len(rec),'J_coverage':sum(jj[0]<=b<=jj[1] for _,_,b,_,_,jj,hh in rec),'H_coverage':sum(hh[0]<=b<=hh[1] for _,_,b,_,_,jj,hh in rec),'J_binary':sum(state(jj)!='UNRESOLVED' for *_,jj,hh in rec),'H_binary':sum(state(hh)!='UNRESOLVED' for *_,jj,hh in rec),'J_correct_binary':sum((state(jj)=='ABOVE' and b>TH) or (state(jj)=='BELOW' and b<TH) for _,_,b,_,_,jj,hh in rec),'H_correct_binary':sum((state(hh)=='ABOVE' and b>TH) or (state(hh)=='BELOW' and b<TH) for _,_,b,_,_,jj,hh in rec),'component_both':sum(U[0]<=u<=U[1] and S[0]<=s<=S[1] for _,_,b,u,s,jj,hh in rec),'median_H_over_J':median(float((hh[1]-hh[0])/(jj[1]-jj[0])) for *_,jj,hh in rec if jj[1]>jj[0])}
        log.append(row);print(json.dumps(row))
    # Same data, compare all training-pair compatible sets at fixed mean query.
    pairs=[]
    for h in HS:
        for a,b in combinations(train,2):
            reg=regions([a,b],R,h);j=limits(reg,ref);H=marginal(reg,ref);checks+=oracle(reg,ref)
            pairs.append({'h':float(h),'a':a[0],'b':b[0],'J_lo':float(j[0]) if j else None,'J_hi':float(j[1]) if j else None,'H_lo':float(H[0]) if H else None,'H_hi':float(H[1]) if H else None,'J_state':state(j) if j else 'EMPTY','H_state':state(H) if H else 'EMPTY'})
    # Baseline point models frozen on 2015 monthly rows; extreme pair selected by x only.
    mx=mean(x[1] for x in train);my=mean(x[2] for x in train);k=sum((x[1]-mx)*(x[2]-my) for x in train)/sum((x[1]-mx)**2 for x in train);a=min(train,key=lambda x:x[1]);b=max(train,key=lambda x:x[1]);slope=(b[2]-a[2])/(b[1]-a[1]);
    baseline={key:{'mean_MAE':float(mean(abs(my-x[2]) for x in hold)),'ols_MAE':float(mean(abs(my+k*(x[1]-mx)-x[2]) for x in hold)),'pair_MAE':float(mean(abs(a[2]+slope*(x[1]-a[1])-x[2]) for x in hold))} for key,hold in [('monthly',test),('daily',daily)]}
    for name,items in [('nist_predictions.csv',rows),('nist_pairs.csv',pairs)]:
        if items:
            with (ROOT/name).open('w') as f:w=csv.DictWriter(f,fieldnames=items[0]);w.writeheader();w.writerows(items)
    out={'train_months':len(train),'test_months':len(test),'test_days':len(daily),'reference_share':float(ref),'r':float(R),'threshold':float(TH),'scenarios':log,'baselines':baseline,'lp_checks':checks,'pair_cases':len(pairs),'train_share_range':[float(min(x[1] for x in train)),float(max(x[1] for x in train))],'test_share_range':[float(min(x[1] for x in test)),float(max(x[1] for x in test))],'anchors':[a[0],b[0]]}
    (ROOT/'nist_results.json').write_text(json.dumps(out,indent=2)+'\n');print('LP checks',checks,'pairs',len(pairs),baseline)
if __name__=='__main__':main()
