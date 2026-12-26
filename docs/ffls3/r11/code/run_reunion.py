"""R11 fixed/rolling daily test and fixed cross-scale 30-min stress, label-blind."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import lsq_linear
from erir import Q,relative_box,solve,oracle,classify
from transport import bounds
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results';K=28
V=tuple(dict.fromkeys(tuple(Q(x) for x in v) for v in json.loads((ROOT/'inputs/frozen_vertices.json').read_text())))
def read(scale):
    z=bounds(pd.read_csv(ROOT/'inputs'/f'reunion_{scale}.csv'),np.array([[float(x) for x in v] for v in V]))
    return z.sort_values('day' if scale=='day' else 'window').reset_index(drop=True)
def bxs(z,radii):
    b={}
    for i,t in z.iterrows():
        b[i]={d:relative_box(t.dc1,t.ac1,t.dc2,t.ac2,d,V) for d in radii}
        if 0 in radii: assert b[i][0][0]==b[i][0][1]
        for d1,d2 in zip(radii,radii[1:]):
            p,g=b[i][d1];P,G=b[i][d2];assert P[0]<=p[0]<=g[0]<=G[0] and G[1]<=g[1]<=p[1]<=P[1]
    return b
def main():
    daily=read('day');half=read('window');cal=daily.iloc[:K];test=daily.iloc[K:];half=half[half.day>cal.day.max()].reset_index(drop=True)
    assert len(cal)==K and cal.day.max()<test.day.min() and cal.day.max()<half.day.min()
    b=bxs(daily,[0,.0025,.005,.01]); print('Daily boxes complete',flush=True)
    h=bxs(half,[.005]); print('Half-hour boxes complete',flush=True)
    ledger=[];cert=[];checks=0
    def parameters(c,mode):
        nonlocal checks
        def rep(r,d=0,t=1):
            nonlocal checks
            I=[b[i][d][t] for i in c.index];ans=solve(I,r)
            assert ans[:2]==oracle(I,r);checks+=1;return ans
        p={'frozen':(Q(0),Q(0),0),'full':rep(0),'point':rep(1)}
        for delta in (.0025,.005,.01):
            P=rep(1,delta,0);G=rep(1,delta,1);assert P[1]<=p['point'][1]<=G[1]
            cert.append(dict(mode=mode,cal_start=c.day.min(),cal_end=c.day.max(),delta=delta,point_dilation=float(p['point'][1]),possible_shift=float(P[0]),possible_dilation=float(P[1]),guaranteed_shift=float(G[0]),guaranteed_dilation=float(G[1]),retained_P=P[2],retained_G=G[2]))
            p['P'+str(delta)]=P;p['G'+str(delta)]=G
        norm=c.invload.median();fit=lsq_linear(np.c_[np.ones(len(c)),-c.invload/norm],c.y,bounds=([0,0],[1,np.inf]));assert fit.success
        rad=max(abs(c.y-np.c_[np.ones(len(c)),-c.invload/norm]@fit.x))
        return p,norm,fit.x,rad,c.y.min(),c.y.max()
    def evals(c,t,box,mode,scale,params):
        p,norm,coef,rad,mn,mx=params
        for i,x in t.iterrows():
            assert c.day.max()<x.day
            for m in list(p)+['range','local_loss']:
                if m in p:
                    s,w,_=p[m];l=x.lo+float(s)-float(w);u=x.hi+float(s)+float(w);status=classify(*box[i][.005],s,w)
                    # Exact rational nominal eligibility independently checked.
                else:
                    if m=='range':l,u=mn,mx
                    else: center=coef[0]-coef[1]*x.invload/norm;l,u=center-rad,center+rad
                    status='not applicable'
                cov=l<=x.y<=u;score=u-l+20*max(l-x.y,0)+20*max(x.y-u,0)
                ledger.append(dict(scale=scale,mode=mode,day=x.day,window=x.get('window',x.day),label=x.label,slots=x.slots,cal_end=c.day.max(),method=m,y=x.y,l=l,u=u,covered=cov,width_pp=100*(u-l),score_pp=100*score,status=status))
    fix=parameters(cal,'fixed');evals(cal,test,b,'fixed','day',fix);evals(cal,half,h,'fixed cross-scale','30min',fix)
    for j in range(K,len(daily)):
        c=daily.iloc[j-K:j];t=daily.iloc[j:j+1];evals(c,t,b,'rolling','day',parameters(c,'rolling'))
    z=pd.DataFrame(ledger);assert (z.cal_end<z.day).all()
    def summ(v):
        return pd.Series(dict(n=len(v),coverage=v.covered.mean(),width_pp=v.width_pp.mean(),score_pp=v.score_pp.mean(),guaranteed=(v.status=='guaranteed').sum(),ambiguous=(v.status=='ambiguous').sum(),impossible=(v.status=='impossible').sum()))
    summary=z.groupby(['scale','mode','method']).apply(summ,include_groups=False).reset_index()
    grouped=z.groupby(['scale','mode','method','label']).apply(summ,include_groups=False).reset_index()
    for _,v in z.groupby(['scale','mode','method']):assert not v.window.duplicated().any()
    z.to_csv(OUT/'reunion_ledger.csv.gz',compression='gzip',index=False);summary.to_csv(OUT/'reunion_summary.csv',index=False);grouped.to_csv(OUT/'reunion_labels.csv',index=False);pd.DataFrame(cert).to_csv(OUT/'reunion_certificates.csv',index=False)
    r=[]
    for m in ['frozen','full','point','P0.005','G0.005']:
        v=z[(z.scale=='30min')&(z.method==m)&z.label.isin(['all shaded','no imposed shading'])].copy()
        v['imp']=(v.status=='impossible').astype(int);a=v.groupby(['day','label']).imp.agg(['sum','count']).unstack(fill_value=0).fillna(0)
        if ('count','all shaded') not in a or ('count','no imposed shading') not in a:continue
        rng=np.random.default_rng(1729);N=len(a);idx=rng.integers(0,N,(2000,N));s=a[('sum','all shaded')].to_numpy();n=a[('count','all shaded')].to_numpy();u=a[('sum','no imposed shading')].to_numpy();v=a[('count','no imposed shading')].to_numpy()
        ns=n[idx].sum(1);nv=v[idx].sum(1);ok=(ns>0)&(nv>0);dist=s[idx].sum(1)[ok]/ns[ok]-u[idx].sum(1)[ok]/nv[ok]
        r.append(dict(method=m,days=N,shaded_days=int((n>0).sum()),unshaded_days=int((v>0).sum()),shaded_windows=int(n.sum()),unshaded_windows=int(v.sum()),difference_pp=100*(s.sum()/n.sum()-u.sum()/v.sum()),lo_pp=100*np.quantile(dist,.025),hi_pp=100*np.quantile(dist,.975),valid_resamples=int(ok.sum())))
    pd.DataFrame(r).to_csv(OUT/'reunion_label_bootstrap.csv',index=False)
    qa=dict(daily_eligible=len(daily),daily_test=len(test),half_hour_test=len(half),cal_start=cal.day.min(),cal_end=cal.day.max(),test_start=test.day.min(),test_end=test.day.max(),daily_boxes=len(daily)*4,half_hour_boxes=len(half),oracle_checks=checks,predictions=len(z),cal_label_counts=cal.label.value_counts().to_dict(),test_label_counts=test.label.value_counts().to_dict(),half_label_counts=half.label.value_counts().to_dict(),fixed_parameters={m:[float(a),float(w),k] for m,(a,w,k) in fix[0].items()},y_above_one_daily=int((daily.y>1).sum()),y_above_one_half=int((half.y>1).sum()))
    (OUT/'reunion_qa.json').write_text(json.dumps(qa,indent=2));print(json.dumps(qa,indent=2));print(summary.to_string(index=False));print(pd.DataFrame(r).to_string(index=False))
if __name__=='__main__':main()
