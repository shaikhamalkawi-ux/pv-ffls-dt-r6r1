"""Frozen held-site transfer and separate local refits; site-level uncertainty.
Run after intake_r04.py in the output folder. Uses inherited exact geometry,
but site-month rather than month-only fit rows. No held test target in fitting.
"""
import sys,json,math
from pathlib import Path
from fractions import Fraction as F
import numpy as np,pandas as pd
from scipy.optimize import linprog
from nist_poly import constraints,regions,limits,marginal,oracle
P=Path(sys.argv[1]);POW=['dc1','ac1','dc2','ac2'];R=F('.0025');TH=[.85,.90,.95];MARGINS=[0,.0025,.005,.01,.015,.02,.03,.05]
KINDS=['joint','load'] if '--dc-only' in sys.argv else ['joint','load','temp','state']
METHODS=['marginal','joint','load','temp','state','ols90','median90','load_share_ols90','load_cal90']
def obs(s):
 d1,a1,d2,a2=[int(s[x]) for x in POW];D=d1+d2
 assert D>0
 return F(d1,D),F(a1+a2,D)
def key(r,k):
 return ('all',) if k=='joint' else (int(r.load),) if k=='load' else (int(r.thermal),) if k=='temp' else (int(r.load),int(r.thermal))
def min_h(rows):
 hs=[]
 for sig in (1,-1):
  abc=constraints(rows,R,F(0),sig)
  A=[[float(a),float(b),0 if i<5 else -1] for i,(a,b,c) in enumerate(abc)]
  q=linprog([0,0,1],A_ub=A,b_ub=[float(c) for a,b,c in abc],bounds=[(None,None),(None,None),(0,None)],method='highs')
  assert q.success;hs.append(q.fun)
 return min(hs)
def polygons(fit,pooled=False):
 models={};audit=[]
 for kind in KINDS:
  models[kind]={}
  if fit.empty:continue
  x=fit.copy();x['key']=[key(r,kind) for r in x.itertuples()];x['month']=x.day.str[:7]
  for k,d in x.groupby('key'):
   rr=[];site=set();months=set()
   for (s,m),g in d.groupby(['site','month']):
    if g.slots.sum()<4:continue
    p,b=obs(g[POW].sum());rr.append((s+'|'+m,p,b));site.add(s);months.add(m)
   if len(months)<3 or (pooled and len(site)<2):continue
   hm=min_h(rr);h=F(str(max(.01,math.ceil(hm*10000-1e-10)/10000+.0025)))
   re=regions(rr,R,h)
   assert limits(re,F(1,2)) is not None
   checks=sum(oracle(re,z) for z in (F(0),F(1,2),F(1)))
   models[kind][k]=re
   audit.append(dict(kind=kind,state=str(k),rows=len(rr),months=len(months),sites=len(site),hmin=hm,h=float(h),lp_checks=checks,vertices=[[[float(u),float(s)] for u,s in poly] for _,poly,_ in re]))
 return models,audit
def band(d,models,kind):
 k='joint' if kind=='marginal' else kind
 if d.empty:return None
 arr={}
 for row in d.itertuples():
  q=key(row,k);a=arr.setdefault(q,[0,0,0,0])
  for i,n in enumerate(POW):a[i]+=int(getattr(row,n))
 den=sum(a[0]+a[2] for a in arr.values());lo=F(0);hi=F(0)
 if den<=0:return None
 for q,a in arr.items():
  if q not in models[k]:return None
  dd=a[0]+a[2];p=F(a[0],dd);reg=models[k][q]
  L,U=(marginal if kind=='marginal' else limits)(reg,p)
  lo+=F(dd,den)*L;hi+=F(dd,den)*U
 return float(lo),float(hi)
def features(g):
 p,y=map(float,obs(g[POW].sum()))
 loads=g.groupby('load')[['dc1','dc2']].sum().sum(axis=1)
 tot=loads.sum()
 return y,np.array([1.,p]),np.array([1.,p,loads.get(1,0)/tot,loads.get(2,0)/tot])
def q90(v):
 v=sorted(v);i=math.ceil(.9*(len(v)+1));return v[i-1] if i and i<=len(v) else None
def fit_model(d,pooled):
 fit=d[d.split=='fit'];cal=d[d.split=='cal']
 models,audit=polygons(fit,pooled)
 tr=[features(g) for _,g in fit.groupby(['site','day'])]
 ca=[(g,*features(g)) for _,g in cal.groupby(['site','day'])]
 if len(tr)<10:return models,{},None,audit
 yt=np.array([x[0] for x in tr]);X=np.array([x[1] for x in tr]);Z=np.array([x[2] for x in tr])
 b=np.linalg.lstsq(X,yt,rcond=None)[0];c=np.linalg.lstsq(Z,yt,rcond=None)[0];m=float(np.median(yt))
 base={'ols90':(b,q90([abs(y-x@b) for _,y,x,z in ca])),
       'median90':(m,q90([abs(y-m) for _,y,x,z in ca])),
       'load_share_ols90':(c,q90([abs(y-z@c) for _,y,x,z in ca]))}
 ex=[]
 for g,y,x,z in ca:
  q=band(g,models,'load')
  if q:ex.append(max(0,q[0]-y,y-q[1]))
 return models,base,q90(ex),audit
def evaluate(g,f):
 models,base,q,audit=f;y,x,z=features(g);out={}
 for name in ['marginal',*KINDS]:out[name]=band(g,models,name)
 if out['marginal'] is not None and out['joint'] is not None:
  l,u=out['joint'];a,b=out['marginal'];assert a-1e-12<=l<=u<=b+1e-12
 for n in ['ols90','median90','load_share_ols90']:
  if n not in base or base[n][1] is None:out[n]=None;continue
  coef,k=base[n];p=coef if n=='median90' else float((x if n=='ols90' else z)@coef)
  out[n]=(p-k,p+k)
 h=out['load'];out['load_cal90']=(h[0]-q,h[1]+q) if h and q is not None else None
 return y,out
def stats(d):
 n=len(d);i=int(d.issued.sum());w=int(d.wrong.sum());return dict(n=n,issued=i,wrong=w,covered=int(d.covered.sum()),risk=w/i if i else np.nan,issuance=i/n if n else np.nan,coverage=d.covered.mean(),mean_width=(d.hi-d.lo).mean())
def main():
 d=pd.read_csv(P/'brazil_daily_states.csv',dtype={'site':str});audit=[];rows=[]
 for mode,ds in d.groupby('mode'):
  dev=ds[ds.role=='development'];held=ds[ds.role=='held_out']
  if dev.empty or held.empty:continue
  frozen=fit_model(dev,True)
  audit.append(dict(mode=mode,model='frozen',scope='development',fit_sites=sorted(dev[dev.split=='fit'].site.unique()),polygons=frozen[-1]))
  for site,sd in held.groupby('site'):
   local=fit_model(sd,False);audit.append(dict(mode=mode,model='local',scope=site,fit_sites=[site],polygons=local[-1]))
   test=sd[sd.split=='test']
   for scale in ['daily','monthly']:
    for period,g in test.groupby(test.day if scale=='daily' else test.day.str[:7]):
     if scale=='monthly' and g.day.nunique()<5:continue
     for typ,f in [('frozen',frozen),('local',local)]:
      y,results=evaluate(g,f)
      for m,iv in results.items():
       l,u=iv if iv is not None else (np.nan,np.nan)
       for th in TH:
        decision='ABSTAIN' if iv is None else 'ABOVE' if l>th else 'BELOW' if u<th else 'UNRESOLVED'
        issue=decision in ['ABOVE','BELOW'];wrong=issue and not ((decision=='ABOVE' and y>th) or (decision=='BELOW' and y<th))
        score=l-th if decision=='ABOVE' else th-u if decision=='BELOW' else np.nan
        rows.append(dict(mode=mode,site=site,model=typ,scale=scale,period=period,method=m,threshold=th,observed=y,lo=l,hi=u,decision=decision,score=score,issued=issue,wrong=wrong,covered=bool(iv and l<=y<=u),slots=int(g.slots.sum())))
  print(mode,'dev',dev.site.nunique(),'held',held.site.nunique(),'polys',len(frozen[-1]),flush=True)
 if not rows:
  (P/'no_external_outcome.txt').write_text('No held-out evaluable outcomes. No performance results.\n');return
 df=pd.DataFrame(rows);df.to_csv(P/'brazil_decision_ledger.csv',index=False)
 summary=[]
 for keys,g in df.groupby(['mode','model','scale','threshold','method','site']):
  summary.append(dict(zip(['mode','model','scale','threshold','method','site'],keys))|stats(g))
 s=pd.DataFrame(summary);s.to_csv(P/'brazil_site_metrics.csv',index=False)
 p=df[(df['mode']=='primary')&(df.threshold==.90)&(df.scale=='daily')];curves=[];matched=[]
 for keys,g in p.groupby(['site','model']):
  n=g[g.method=='joint'].shape[0]
  for m,r in g.groupby('method'):
   for margin in MARGINS:
    issue=r.issued&(r.score>margin);i=int(issue.sum());w=int((r.wrong&issue).sum())
    curves.append(dict(site=keys[0],model=keys[1],method=m,margin=margin,n=n,issued=i,wrong=w))
  by={m:r[r.issued].sort_values(['score','period'],ascending=[False,True]) for m,r in g.groupby('method')}
  for k in sorted(set(int(n*f) for f in (.1,.25,.5,.75))):
   if not k:continue
   for m,r in by.items():
    if len(r)<k:continue
    w=int(r.head(k).wrong.sum());joint=by['joint']
    matched.append(dict(site=keys[0],model=keys[1],method=m,k=k,n=n,wrong=w,risk=w/k,delta_vs_joint=(w-int(joint.head(k).wrong.sum()))/k if len(joint)>=k else np.nan))
 pd.DataFrame(curves).to_csv(P/'brazil_risk_curves.csv',index=False)
 pd.DataFrame(matched).to_csv(P/'brazil_matched_issuance.csv',index=False)
 (P/'brazil_fit_audit.json').write_text(json.dumps(audit,indent=2))
 print(s[(s['mode']=='primary')&(s.threshold==.90)&(s.scale=='daily')].groupby(['model','method'])[['n','issued','wrong','covered']].sum().to_string())
if __name__=='__main__':main()
