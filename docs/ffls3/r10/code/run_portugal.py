"""R10 experiment: fixed and daily rolling chronological replay on nine region pairs.
Uses archived frozen FFLS vertices. No fit to held-out outcomes; all eligible days kept."""
from pathlib import Path
from fractions import Fraction as F
import json,numpy as np,pandas as pd
from scipy.optimize import linprog,lsq_linear
from sklearn.ensemble import RandomForestRegressor
from erir import Q,solve,relative_box,classify
from transport import vertices,bounds
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results';K=28;DS=(0,.0025,.005,.01)
V=tuple(tuple(Q(x) for x in v) for v in json.loads((ROOT/'inputs'/'frozen_vertices.json').read_text()))
def sc(y,l,u):return u-l+20*np.maximum(l-y,0)+20*np.maximum(y-u,0)
def qfit(x,y,q):
    n=len(y);X=np.c_[np.ones(n),x];v=linprog(np.r_[0.,0.,np.repeat(q,n),np.repeat(1-q,n)],A_eq=np.c_[X,np.eye(n),-np.eye(n)],b_eq=y,bounds=[(None,None)]*2+[(0,None)]*(2*n),method='highs')
    assert v.success;return v.x[:2]
def fit_point(x,y):
    X=np.c_[np.ones(len(x)),x];return np.linalg.solve(X.T@X+np.diag([1e-9,.01]),X.T@y)
def wpq(a,w,q):
    j=np.argsort(a); return a[j][np.searchsorted(np.cumsum(w[j]),q*w.sum(),side="left").clip(0,len(a)-1)]
def baselines(c,t,seed):
    y=c.y.to_numpy();x=c.invload.to_numpy()/c.invload.median();xt=t.invload.to_numpy()/c.invload.median()
    X=np.c_[np.ones(len(x)),x];XT=np.c_[np.ones(len(xt)),xt]
    z=lsq_linear(np.c_[np.ones(len(x)),-x],y,bounds=([0,0],[1,np.inf]));assert z.success
    yhat=np.c_[np.ones(len(x)),-x]@z.x;rad=max(abs(y-yhat));pl=np.c_[np.ones(len(xt)),-xt]@z.x
    b={'range':(np.repeat(min(y),len(t)),np.repeat(max(y),len(t))), 'local_loss':(pl-rad,pl+rad)}
    if len(c)!=28:return b
    ql=qfit(x[:14],y[:14],.05);qu=qfit(x[:14],y[:14],.95)
    a=X[14:]@ql;d=X[14:]@qu;l=np.minimum(a,d);u=np.maximum(a,d)
    w=max(0,np.max(np.maximum(l-y[14:],y[14:]-u)));a=XT@ql;d=XT@qu;b['CQR']=(np.minimum(a,d)-w,np.maximum(a,d)+w)
    # EnbPI-style: 40 bootstrap ridge predictors, signed out-of-bag residuals
    rng=np.random.default_rng(seed);co=[];oob=np.zeros((40,len(x)),bool)
    for j in range(40):
        ids=rng.integers(0,len(x),len(x));co.append(fit_point(x[ids],y[ids]));oob[j]=~np.isin(np.arange(len(x)),ids)
    co=np.array(co);P=co@X.T;counts=oob.sum(axis=0);assert min(counts)>0
    residual=y-(P*oob).sum(axis=0)/counts
    low,high=np.quantile(residual,[.05,.95]);pt=np.mean(co@XT.T,axis=0);b['EnbPI_style']=(pt+low,pt+high)
    # SPCI-inspired: conditional signed residual quantiles via random-forest leaf weights.
    # Train point regression on first 14; fit conditional residual distribution on later 14.
    beta=fit_point(x[:14],y[:14]);rv=y[14:]-X[14:]@beta
    Z=np.array([rv[i-3:i] for i in range(3,len(rv))]);target=rv[3:]
    rf=RandomForestRegressor(n_estimators=32,min_samples_leaf=2,max_depth=3,random_state=seed,n_jobs=1).fit(Z,target)
    leaves=rf.apply(Z);testleaf=rf.apply(rv[-3:].reshape(1,-1))[0]
    same=leaves==testleaf;weights=(same/np.maximum(same.sum(axis=0),1)).mean(axis=1)
    low,high=wpq(target,weights,.05),wpq(target,weights,.95);pt=XT@beta
    b['SPCI_style']=(pt+low,pt+high)
    return b
def main():
    g=bounds(pd.read_csv(ROOT/'inputs'/'portugal_daily.csv'),np.array([[float(x) for x in v] for v in V]))
    allboxes={};rec=[];cert=[];sens=[];win=0
    for i,t in g.iterrows():
        allboxes[i]={d:relative_box(t.dc1,t.ac1,t.dc2,t.ac2,d,V) for d in DS}
        assert allboxes[i][0][0]==allboxes[i][0][1] or abs(float(allboxes[i][0][0][0]-allboxes[i][0][1][0]))<1e-12
        # At zero uncertainty, possible and guaranteed are identical.
        assert allboxes[i][0][0]==allboxes[i][0][1]
        for d1,d2 in zip(DS,DS[1:]):
            p,g1=allboxes[i][d1];p2,g2=allboxes[i][d2]
            assert p2[0]<=p[0]<=g1[0]<=g2[0] and g2[1]<=g1[1]<=p[1]<=p2[1]
    def param(c,r,d=0,typ=1):
        I=[allboxes[i][d][typ] for i in c.index];return solve(I,r)
    def pred(t,s,w):
        return t.lo.to_numpy()+float(s)-float(w),t.hi.to_numpy()+float(s)+float(w)
    for ksite,(site,z) in enumerate(g.groupby('site')):
        z=z.sort_values('day');assert z.day.is_unique
        # equal test dates for fixed and daily rolling; no future outcomes used.
        for mode in ['fixed','rolling']:
            pairs=[(z.iloc[:K],z.iloc[K:])] if mode=='fixed' else [(z.iloc[j-K:j],z.iloc[j:j+1]) for j in range(K,len(z))]
            for c,t in pairs:
                assert len(c)==K and c.day.max()<t.day.min();win+=1
                rr=[0,1,2,4]
                ss=[]
                for r in rr:
                    a,w,_=param(c.iloc[:14],r);l,u=pred(c.iloc[14:],a,w);ss.append(sc(c.y.to_numpy()[14:],l,u).mean())
                choose=rr[int(np.argmin(ss))]
                pars={'frozen':(F(0),F(0),None),'full':param(c,0),'r1':param(c,1),'adaptive_r':param(c,choose)}
                for d in DS[1:]:
                    P=param(c,1,d,0);G=param(c,1,d,1);assert P[1]<=pars['r1'][1]<=G[1]
                    pars[f'P{d}']=P;pars[f'G{d}']=G
                    cert.append(dict(site=site,mode=mode,first=c.day.iloc[0],last=c.day.iloc[-1],test_start=t.day.iloc[0],delta=d,r=1,possible_shift=float(P[0]),possible_dilation=float(P[1]),guaranteed_shift=float(G[0]),guaranteed_dilation=float(G[1]),point_dilation=float(pars['r1'][1]),possible_retained=P[2],guaranteed_retained=G[2],adaptive_r=choose))
                methods=baselines(c,t,20261227+ksite*1000+int(c.index[-1]));methods.update({k:pred(t,a,w) for k,(a,w,_) in pars.items()})
                for m,(l,u) in methods.items():
                    assert np.isfinite(l).all() and np.isfinite(u).all() and (l<=u).all()
                    for j,(i,v) in enumerate(t.iterrows()):
                        y=v.y;th=c.y.median();width=u[j]-l[j];decision='above' if l[j]>th and width<=.03 else 'below' if u[j]<th and width<=.03 else 'abstain'
                        status=None
                        if m in pars:status=classify(*allboxes[i][.005],*pars[m][:2])
                        rec.append(dict(site=site,region=v.plant,mode=mode,method=m,day=v.day,commission_end=c.day.iloc[-1],y=y,lo=l[j],hi=u[j],covered=l[j]<=y<=u[j],width=width,score=float(sc(y,l[j],u[j])),status_delta005=status,decision=decision,wrong=(decision=='above' and y<=th) or (decision=='below' and y>=th),threshold=th,raw_negative=v.negative_ac_slots>0,adaptive_r=choose))
        # common days 56+; varying calibration lengths from beginning (fixed window primary sensitivity).
        t=z.iloc[56:]
        for k in (7,14,28,56):
            c=z.iloc[:k]
            for m,r in [('full',0),('r1',1)]:
                a,w,_=param(c,r);l,u=pred(t,a,w)
                for j,(i,v) in enumerate(t.iterrows()):sens.append(dict(site=site,k=k,method=m,day=v.day,score=float(sc(v.y,l[j],u[j])),width=u[j]-l[j],covered=l[j]<=v.y<=u[j]))
    p=pd.DataFrame(rec);p['issued']=p.decision!='abstain'
    for (mode,m),z in p.groupby(['mode','method']):
        assert not z.duplicated(['site','day']).any()
        assert len(z)==len(g)-K*g.site.nunique()
        assert (z.commission_end<z.day).all()
    p.to_csv(OUT/'portugal_ledger.csv.gz',index=False,compression='gzip')
    pd.DataFrame(cert).to_csv(OUT/'portugal_certificates.csv',index=False);pd.DataFrame(sens).to_csv(OUT/'portugal_window_sensitivity.csv',index=False)
    def summ(z):
        return pd.Series(dict(n=len(z),coverage=z.covered.mean(),width_pp=100*z.width.mean(),score_pp=100*z.score.mean(),guaranteed=(z.status_delta005=='guaranteed').sum(),ambiguous=(z.status_delta005=='ambiguous').sum(),impossible=(z.status_delta005=='impossible').sum(),issued=z.issued.sum(),wrong=z.wrong.sum()))
    agg=p.groupby(['mode','method']).apply(summ,include_groups=False).reset_index(); agg.to_csv(OUT/'portugal_summary.csv',index=False)
    site=p.groupby(['region','mode','method']).apply(summ,include_groups=False).reset_index();site.to_csv(OUT/'portugal_region_summary.csv',index=False)
    # region flag based on input audit only, report all and sensitivity; not training/test removal.
    flag=set(g.loc[(g.negative_ac_slots>0)|(g.y>1),'plant'])
    clean=site[~site.region.isin(flag)].groupby(['mode','method'])[['coverage','width_pp','score_pp']].mean().reset_index();clean.to_csv(OUT/'portugal_no_flag_macro.csv',index=False)
    boot=[];rng=np.random.default_rng(1729)
    for mode in ['fixed','rolling']:
        z=p[p['mode']==mode].pivot(index=['site','day'],columns='method',values='score').reset_index()
        for m in ['r1','adaptive_r','G0.005','EnbPI_style','SPCI_style']:
            diff=100*(z[m]-z['full']);ts=pd.to_datetime(z.day)
            for size in [7,14,28]:
                a=pd.DataFrame({'d':diff,'block':(ts-ts.min()).dt.days//size}).groupby('block').d.agg(['sum','count']);N=len(a);idx=rng.integers(0,N,(2000,N));v=a['sum'].to_numpy()[idx].sum(1)/a['count'].to_numpy()[idx].sum(1)
                boot.append(dict(mode=mode,method=m,block=size,n_blocks=N,difference=diff.mean(),lo=np.quantile(v,.025),hi=np.quantile(v,.975)))
    pd.DataFrame(boot).to_csv(OUT/'portugal_bootstrap.csv',index=False)
    qa=dict(eligible_pair_days=len(g),test_pair_days=len(g)-K*g.site.nunique(),region_pairs=g.site.nunique(),source_files=18,windows=win,uncertainty_boxes=len(g)*len(DS),ledger_rows=len(p),certificates=len(cert),flagged_regions=sorted(flag),negative_ac_slots=int(g.negative_ac_slots.sum()),y_above_one=int((g.y>1).sum()),sensitivity_rows=len(sens),methods=p.method.nunique(),test_start=str(p.day.min()),test_end=str(p.day.max()))
    (OUT/'portugal_qa.json').write_text(json.dumps(qa,indent=2));print(json.dumps(qa,indent=2));print(agg.to_string(index=False))
if __name__=='__main__':main()
