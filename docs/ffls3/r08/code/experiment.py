"""R08: new methods only. Baselines are archived ledgers; frozen geometry unchanged."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
from scipy.optimize import linprog
from robust_repair import solve,residuals,influence,verify
from transport import vertices,bounds,daily_brazil

ROOT=Path(__file__).resolve().parents[1]; IN=ROOT/'inputs'; OUT=ROOT/'results'
NAMES=['brazil','california','direct','pvdb','solarmagix','solarmagix_guard']
V=vertices(IN/'brazil_fit_audit.json')
def load(name):
    g=daily_brazil(IN/'brazil_states.csv') if name=='brazil' else pd.read_csv(IN/(name+'.csv'))
    if 'plant' not in g: g['plant']='California-2107' if name=='california' else g.site
    g['site']=g.site.astype(str);g['plant']=g.plant.astype(str)
    return bounds(g,V)
def S(y,l,u,alpha=.1):return u-l+2/alpha*(np.maximum(l-y,0)+np.maximum(y-u,0))
def params(c,r):
    q=solve(residuals(c.y,c.lo,c.hi),r)
    return float(q[0]),float(q[1]),q[2]
def pred(t,a,w):return t.lo.to_numpy()+a-w,t.hi.to_numpy()+a+w
def quantile_fit(x,y,q):
    X=np.c_[np.ones(len(x)),x];n=len(x)
    # y=X beta + positive residual - negative residual
    z=linprog(np.r_[0.,0.,np.full(n,q),np.full(n,1-q)],A_eq=np.c_[X,np.eye(n),-np.eye(n)],b_eq=y,
        bounds=[(None,None)]*2+[(0,None)]*(2*n),method='highs')
    assert z.success
    return z.x[:2]
def cqr(c,t):
    train,cal=c.iloc[:14],c.iloc[14:]
    assert train.day.max()<cal.day.min()<t.day.min()
    norm=train.invload.median()
    low=quantile_fit(train.invload.to_numpy()/norm,train.y.to_numpy(),.05)
    high=quantile_fit(train.invload.to_numpy()/norm,train.y.to_numpy(),.95)
    def qpred(g):
        X=np.c_[np.ones(len(g)),g.invload.to_numpy()/norm];a,b=X@low,X@high
        return np.minimum(a,b),np.maximum(a,b)
    a,b=qpred(cal);radius=np.maximum.reduce([a-cal.y.to_numpy(),cal.y.to_numpy()-b,np.zeros(len(cal))]).max()
    a,b=qpred(t);return a-radius,b+radius
def selector(c,t):
    tr,val=c.iloc[:14],c.iloc[14:];assert tr.day.max()<val.day.min()<=val.day.max()<t.day.min()
    candidates=['frozen','full','r1']
    preds=[pred(val,0,0),pred(val,*params(tr,0)[:2]),pred(val,*params(tr,1)[:2])]
    sc=[float(S(val.y.to_numpy(),l,u).mean()) for l,u in preds]
    choice=candidates[int(np.argmin(sc))]
    a,w=(0.,0.) if choice=='frozen' else params(c,int(choice=='r1'))[:2]
    return pred(t,a,w),choice,sc
def emit(name,mode,c,t,rec,certs,inf):
    assert len(c)==28 and c.day.max()<t.day.min()
    I=residuals(c.y,c.lo,c.hi); full=solve(I)
    methods={};ss=c.site.iloc[0];month=t.day.iloc[0][:7] if mode=='monthly' else 'fixed'
    for r in (1,2,4):
        a,w,kept=solve(I,r)
        methods['robust_r'+str(r)]=pred(t,float(a),float(w))
        certs.append(dict(cohort=name,mode=mode,site=ss,window=month,first=c.day.min(),last=c.day.max(),test_first=t.day.min(),r=r,retained=kept,shift=float(a),dilation=float(w),full_shift=float(full[0]),full_dilation=float(full[1])))
        assert w<=full[1]
    methods['CQR_14_14']=cqr(c,t)
    methods['past_selector'],ch,sc=selector(c,t)
    certs[-1].update(selector=ch,validation_frozen=sc[0],validation_full=sc[1],validation_robust=sc[2])
    for j,(da,dw,H) in enumerate(influence(I)):
        inf.append(dict(cohort=name,mode=mode,site=ss,window=month,day=c.day.iloc[j],shift_influence=float(da),dilation_influence=float(dw),hausdorff_influence=float(H)))
    for m,(l,u) in methods.items():
        assert np.isfinite(l).all() and np.isfinite(u).all() and (l<=u).all()
        z=t[['site','plant','day','y']].copy();z['cohort']=name;z['mode']=mode;z['method']=m;z['lo']=l;z['hi']=u
        z['threshold']=float(c.y.median());rec.append(z)
def summarize(d):
    d['covered']=(d.lo<=d.y)&(d.y<=d.hi);d['width']=d.hi-d.lo
    for alpha in (.05,.1,.2):d[f'score_{alpha}']=S(d.y,d.lo,d.hi,alpha)
    d['issued']=(d.lo>d.threshold)|(d.hi<d.threshold)
    d['wrong']=((d.lo>d.threshold)&(d.y<=d.threshold))|((d.hi<d.threshold)&(d.y>=d.threshold))
    cols=['cohort','mode','method']
    agg=dict(n=('y','size'),coverage=('covered','mean'),width=('width','mean'),score05=('score_0.05','mean'),score10=('score_0.1','mean'),score20=('score_0.2','mean'),issued=('issued','sum'),wrong=('wrong','sum'))
    s=d.groupby(cols).agg(**agg).reset_index();s.to_csv(OUT/'summary.csv',index=False)
    site=d.groupby(cols+['plant']).agg(**agg).reset_index();site.to_csv(OUT/'plant_summary.csv',index=False)
    site.groupby(cols).agg(plants=('plant','nunique'),coverage=('coverage','mean'),width=('width','mean'),score10=('score10','mean')).reset_index().to_csv(OUT/'macro_summary.csv',index=False)
    return d,s
def bootstrap(d):
    rng=np.random.default_rng(1729);result=[]
    for (cohort,mode),g in d.groupby(['cohort','mode']):
        p=g.pivot(index=['site','day'],columns='method',values='score_0.1')
        for method in ['robust_r1','robust_r2','robust_r4','CQR_14_14','past_selector']:
            pair=(p[method]-p['minimum_repair']).dropna().rename('d').reset_index()
            day=pd.to_datetime(pair.day);origin=day.min()
            for size in [7,14,28]:
                # Synchronized non-overlapping calendar blocks across all devices/sites within cohort.
                blocks=pair.groupby(((day-origin).dt.days//size)).d.agg(['sum','count']);N=len(blocks)
                draws=rng.integers(0,N,(2000,N));v=blocks['sum'].to_numpy()[draws].sum(axis=1)/blocks['count'].to_numpy()[draws].sum(axis=1)
                result.append(dict(cohort=cohort,mode=mode,method=method,days_per_block=size,n_blocks=N,estimate=pair.d.mean(),lo=np.quantile(v,.025),hi=np.quantile(v,.975)))
    pd.DataFrame(result).to_csv(OUT/'paired_block_bootstrap.csv',index=False)
def main():
    rec=[];certs=[];inf=[];base=[];checks=[]
    for name in NAMES:
        g=load(name); N=0
        for site,z in g.groupby('site'):
            z=z.sort_values('day');test=z[z.split=='test'];c=z[z.split!='test'].head(28)
            emit(name,'fixed',c,test,rec,certs,inf)
            for mon,t in test.groupby(test.day.str[:7]):
                c=z[z.day.str[:7]<mon].tail(28)
                if len(c)<28:continue
                emit(name,'monthly',c,t,rec,certs,inf)
        # old ledger slices: no recalibration or refit, only aligned evaluation
        st=pd.read_csv(IN/(name+'_fixed_baseline.csv'));rl=pd.read_csv(IN/(name+'_monthly_baseline.csv'))
        for mode,b in [('fixed',st),('monthly',rl)]:
            b=b.merge(g[['site','day','plant','y']],on=['site','day'],suffixes=('_old',''),validate='many_to_one')
            assert np.max(abs(b.y_old-b.y))<1e-10
            b['cohort']=name;b['mode']=mode;b['site']=b.site.astype(str)
            if mode=='monthly':
                # Same monthly descriptive thresholds as new methods; scores unchanged.
                lookup=pd.concat([x[['site','day','threshold']] for x in rec if x.cohort.iloc[0]==name and x['mode'].iloc[0]==mode and x.method.iloc[0]=='robust_r1'])
                b=b.drop(columns=['threshold'],errors='ignore').merge(lookup,on=['site','day'],validate='many_to_one')
            base.append(b[['cohort','mode','site','plant','day','method','y','lo','hi','threshold']])
        print(name,'new windows',sum(x['cohort']==name and x['r']==1 for x in certs),'test days',len(g[g.split=='test']),flush=True)
    d=pd.concat(rec+base,ignore_index=True)
    for (cohort,mode),z in d.groupby(['cohort','mode']):
        keys=z.groupby('method').apply(lambda x: set(zip(x.site,x.day)),include_groups=False)
        assert all(x==keys.iloc[0] for x in keys)
        assert not z.duplicated(['method','site','day']).any()
        checks.append(dict(cohort=cohort,mode=mode,days=len(keys.iloc[0]),methods=len(keys)))
    d,s=summarize(d);bootstrap(d)
    pd.DataFrame(certs).to_csv(OUT/'certificates.csv',index=False);pd.DataFrame(inf).to_csv(OUT/'influence.csv',index=False)
    # Retain only new-method ledger, old ledgers remain separately preserved as input.
    d[d.method.isin(['robust_r1','robust_r2','robust_r4','CQR_14_14','past_selector'])].to_csv(OUT/'new_ledger.csv.gz',index=False,compression='gzip')
    qa=verify();qa.update(windows=len(certs)//3,robust_certificates=len(certs),influence_rows=len(inf),date_checks=checks,new_prediction_rows=len(d[d.method.isin(['robust_r1','robust_r2','robust_r4','CQR_14_14','past_selector'])]))
    (OUT/'qa.json').write_text(json.dumps(qa,indent=2));print(json.dumps(qa,indent=2))
if __name__=='__main__':main()
