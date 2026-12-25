"""Frozen 2015 fit/calibration; 2016 test. All comparisons use shared eligibility."""
import json, math, sys, os
from pathlib import Path
from fractions import Fraction as F
import numpy as np,pandas as pd
from scipy.optimize import linprog
from nist_poly import regions,limits,marginal,constraints,oracle
P=Path(os.environ.get('R03_RESULTS',str(Path(__file__).resolve().parent))).resolve()
POW=['dc1','ac1','dc2','ac2'];R=F('.0025'); TH=.9;MARGINS=[0,.0025,.005,.01,.015,.02,.03,.05]; SEED=13103
CAP={'canopy':243,'ground':271,'roof':73}
def key(r,kind):
 return ('all',) if kind=='joint' else (int(r.load),) if kind=='load' else (int(r.thermal),) if kind=='temp' else (int(r.load),int(r.thermal))
def sums(d):return d[POW].sum()
def obs(row):
 a,b,c,d=[int(row[k]) for k in POW]; den=a+c
 return (F(a,den),F(b+d,den)) if den>0 else (None,None)
def getrows(group):
 out=[]
 for month,d in group.groupby(group.day.str[:7]):
  if d.minutes.sum()<60:continue
  p,b=obs(sums(d))
  if p is not None:out.append((month,p,b))
 return out
def min_h(rows):
 ans=[]
 for sig in (1,-1):
  cons=constraints(rows,R,F(0),sig); A=[[float(a),float(b),0 if i<5 else -1] for i,(a,b,c) in enumerate(cons)]
  q=linprog([0,0,1],A_ub=A,b_ub=[float(c) for a,b,c in cons],bounds=[(None,None),(None,None),(0,None)],method='highs')
  assert q.success;ans.append(q.fun)
 return min(ans)
def fit_models(fit):
 models={}; audit={}
 for kind in ('joint','load','temp','state'):
  X=fit.copy();X['state']=list(map(lambda r:key(r,kind),X.itertuples()))
  models[kind]={}
  for k,d in X.groupby('state'):
   rr=getrows(d)
   if len(rr)<3:continue
   hm=min_h(rr);h=F(str(max(.01,math.ceil(hm*10000-1e-10)/10000+.0025)))
   reg=regions(rr,R,h); assert limits(reg,F(1,2)) is not None
   check=oracle(reg,F(1,2))+oracle(reg,F(0))+oracle(reg,F(1))
   models[kind][k]=reg
   audit[kind+str(k)]={'months':len(rr),'hmin':hm,'h':float(h),'queries_LP_checks':check,'vertices':[[[float(x),float(y)] for x,y in v] for _,v,_ in reg]}
 return models,audit
def bounds(group,models,kind):
 sub='joint' if kind=='marginal' else kind
 if group.empty:return None,'no_period_rows'
 totals={}
 for row in group.itertuples(index=False):
  k=key(row,sub); a=totals.setdefault(k,[0,0,0,0])
  for i,c in enumerate(POW):a[i]+=int(getattr(row,c))
 tot=sum(a[0]+a[2] for a in totals.values())
 if tot<=0:return None,'zero_denominator'
 lo=F(0);hi=F(0)
 for k,a in totals.items():
  reg=models[sub].get(k)
  if reg is None:return None,'untrained_state'
  den=a[0]+a[2]
  if den<=0:return None,'zero_denominator'
  p=F(a[0],den)
  lim=(marginal if kind=='marginal' else limits)(reg,p)
  if lim is None:return None,'empty_set'
  lo+=F(den,tot)*lim[0];hi+=F(den,tot)*lim[1]
 return (float(lo),float(hi)),'ok'
def ratio_bounds(group,models,pair):
 a=sums(group);dc1,dc2=int(a.dc1),int(a.dc2);ac1,ac2=int(a.ac1),int(a.ac2)
 if min(dc1,dc2,ac2)<=0:return None,None,'zero_denominator'
 x,y=pair.split('-'); scale=F(dc1*CAP[y],dc2*CAP[x]);reg=models['joint'].get(('all',))
 if reg is None:return None,None,'empty_set'
 verts=[(u,s) for _,v,_ in reg for u,s in v]
 actual=float(F(ac1*CAP[y],ac2*CAP[x]))
 if not verts or min(s for u,s in verts)*dc2<=0:return None,actual,'nonpositive_model_denominator'
 vals=[scale*u/s for u,s in verts]
 return (float(min(vals)),float(max(vals))),actual,'ok'
def q90(v):
 if not v:return None
 v=sorted(v);i=math.ceil(.9*(len(v)+1))
 return v[i-1] if i<=len(v) else None
def fit(train):
 fit=train[train.day<'2015-09-01'];cal=train[(train.day>='2015-09-01')&(train.day<'2016')]
 models,audit=fit_models(fit)
 dd=[obs(sums(d)) for _,d in fit.groupby('day')]
 coeff=np.linalg.lstsq(np.array([[1,float(p)] for p,b in dd]),np.array([float(b) for p,b in dd]),rcond=None)[0]
 errors=[];excess=[]
 for _,d in cal.groupby('day'):
  p,b=map(float,obs(sums(d)));errors.append(abs(b-(coeff[0]+coeff[1]*p)))
  band,_=bounds(d,models,'state')
  if band:excess.append(max(0,band[0]-b,b-band[1]))
 return models,coeff,q90(errors),q90(excess),dict(polygons=audit,fit_days=len(dd),cal_days=len(errors),cal_state_valid=len(excess),ols=coeff.tolist(),q_ols=q90(errors),q_state=q90(excess))
def decision(l,u,th=TH,margin=0):
 if l is None or not np.isfinite(l):return 'ABSTAIN',None
 if l>th+margin:return 'ABOVE',l-th
 if u<th-margin:return 'BELOW',th-u
 return 'UNRESOLVED',None
def evaluate(group,fitres,pair):
 models,co,q1,q2,audit=fitres;p,b=map(float,obs(sums(group)))
 out={}
 for name in ('marginal','joint','load','temp','state'):
  out[name]=bounds(group,models,name)
 pred=co[0]+co[1]*p
 out['quantile']=((pred-q1,pred+q1),'ok') if q1 is not None else (None,'insufficient_calibration')
 band,reason=out['state']
 out['state_cal90']=((band[0]-q2,band[1]+q2),'ok') if band and q2 is not None else (None,reason if not band else 'insufficient_calibration')
 ra,actual,reason=ratio_bounds(group,models,pair)
 return out,p,b,ra,actual,reason
def process(ledger,reg):
 results=[];audits={}
 for gate in ledger.gate.unique():
  g=reg[reg.gate==gate];lg=ledger[ledger.gate==gate]
  fits={pair:fit(d[d.day<'2016']) for pair,d in g.groupby('pair')}
  for pair,f in fits.items():audits[gate+'|'+pair]=f[-1]
  base=fits['canopy-ground']
  for pair,d in g.groupby('pair'):
   for mode,fitres in [('local',fits[pair])]+([('frozen',base)] if pair!='canopy-ground' else []):
    test=d[d.day>='2016']; xlg=lg[(lg.pair==pair)&(lg.day>='2016')]
    for scale in ('daily','monthly'):
     groups={k:v for k,v in test.groupby(test.day if scale=='daily' else test.day.str[:7])}
     labels=xlg.day.tolist() if scale=='daily' else sorted(set(xlg.day.str[:7]))
     for day in labels:
      group=groups.get(day)
      eligible=group is not None and (scale=='daily' or group.day.nunique()>=5)
      if not eligible:
       reason=(xlg.set_index('day').at[day,'reason'] if scale=='daily' else 'fewer_than_5_eligible_days')
       for method in ('marginal','joint','load','temp','state','quantile','state_cal90','array_ratio'):
        results.append(dict(gate=gate,pair=pair,mode=mode,scale=scale,period=day,method=method,eligible=False,reason=reason,decision='EXCLUDED'))
       continue
      out,p,b,ratio,actual,reason=evaluate(group,fitres,pair)
      if out['marginal'][0] and out['joint'][0]:
       m,j=out['marginal'][0],out['joint'][0];assert m[0]-1e-12<=j[0]<=j[1]<=m[1]+1e-12
      out['array_ratio']=(ratio,reason)
      for method,(band,reason) in out.items():
       obsval=actual if method=='array_ratio' else b; thr=1. if method=='array_ratio' else TH
       lo,hi=band if band else (None,None);dec,score=decision(lo,hi,thr)
       correct=(dec=='ABOVE' and obsval>thr) or (dec=='BELOW' and obsval<thr) if obsval is not None else False
       issued=dec in ('ABOVE','BELOW')
       results.append(dict(gate=gate,pair=pair,mode=mode,scale=scale,period=day,method=method,eligible=True,reason=reason if dec=='ABSTAIN' else 'straddles_threshold' if dec=='UNRESOLVED' else 'issued',p=p,observed=obsval,lo=lo,hi=hi,decision=dec,score=score,issued=issued,wrong=bool(issued and not correct),covered=bool(band and obsval is not None and lo<=obsval<=hi),minutes=int(group.minutes.sum()),dc1=int(group.dc1.sum()),dc2=int(group.dc2.sum())))
 return pd.DataFrame(results),audits
def boot(eligible,issued,wrong,periods,block=7,seed=SEED):
 # Calendar sequence including excluded dates. Paired draws are reproducible.
 n=len(periods);rng=np.random.default_rng(seed); starts=rng.integers(n,size=(1000,math.ceil(n/block)));ix=((starts[:,:,None]+np.arange(block))%n).reshape(1000,-1)[:,:n]
 en=eligible[ix].sum(axis=1);ii=issued[ix].sum(axis=1);ww=wrong[ix].sum(axis=1)
 risks=ww[ii>0]/ii[ii>0]; rates=ii[en>0]/en[en>0]
 return tuple(np.quantile(risks,[.025,.975])) if len(risks) else (None,None),tuple(np.quantile(rates,[.025,.975])) if len(rates) else (None,None)
def metrics(df):
 summary=[];curves=[];matches=[]
 def boolarr(x,name):return x[name].eq(True).to_numpy()
 for (gate,pair,mode,scale,method),d in df.groupby(['gate','pair','mode','scale','method']):
  d=d.sort_values('period');eligible=boolarr(d,'eligible');base_i=boolarr(d,'issued');base_w=boolarr(d,'wrong');cov=boolarr(d,'covered');n=eligible.sum();i=base_i.sum();w=base_w.sum()
  summary.append(dict(gate=gate,pair=pair,mode=mode,scale=scale,method=method,eligible=n,issued=i,wrong=w,covered=cov.sum(),empty=int((eligible&(d.decision=='ABSTAIN')).sum()),risk=w/i if i else None,issuance=i/n if n else None,coverage=cov.sum()/n if n else None))
  if gate!='main' or scale!='daily' or method=='array_ratio':continue
  for m in MARGINS:
   issued=base_i&(d.score.fillna(-np.inf).to_numpy()>m);wrong=base_w&issued;ni=issued.sum();nw=wrong.sum()
   (rl,rh),(il,ih)=boot(eligible,issued,wrong,d.period.to_numpy())
   (rl14,rh14),_=boot(eligible,issued,wrong,d.period.to_numpy(),14)
   curves.append(dict(pair=pair,mode=mode,method=method,margin=m,eligible=n,issued=ni,wrong=nw,risk=nw/ni if ni else None,issue=ni/n,risk_lo=rl,risk_hi=rh,issue_lo=il,issue_hi=ih,risk_lo14=rl14,risk_hi14=rh14))
 for (pair,mode),g in df[(df.gate=='main')&(df.scale=='daily')&(df.method!='array_ratio')].groupby(['pair','mode']):
  by={m:d[d.issued.eq(True)].sort_values(['score','period'],ascending=[False,True]) for m,d in g.groupby('method')}
  n=int(g[g.method=='joint'].eligible.sum())
  for k in sorted(set([min(map(len,by.values())),*[int(n*x) for x in (.1,.25,.5,.75)]])):
   if not k:continue
   for m,d in by.items():
    if len(d)<k:continue
    chosen=d.head(k); rec=dict(pair=pair,mode=mode,method=m,k=k,n=n,wrong=int(chosen.wrong.sum()),risk=chosen.wrong.sum()/k)
    if len(by['joint'])>=k:
     ref=by['joint'].head(k);cal=sorted(g.period.unique()); idx={v:j for j,v in enumerate(cal)}
     def arrays(sel):
      a=np.zeros(len(cal),int);w=np.zeros(len(cal),int)
      for row in sel.itertuples():
       j=idx[row.period];a[j]=1;w[j]=int(row.wrong)
      return a,w
     a,w=arrays(chosen);b,v=arrays(ref);rng=np.random.default_rng(SEED);L=len(cal);starts=rng.integers(L,size=(1000,math.ceil(L/7)));ix=((starts[:,:,None]+np.arange(7))%L).reshape(1000,-1)[:,:L]
     an=a[ix].sum(1);bn=b[ix].sum(1);ok=(an>0)&(bn>0)
     diff=w[ix].sum(1)[ok]/an[ok]-v[ix].sum(1)[ok]/bn[ok]
     rec.update(delta_vs_joint=rec['risk']-ref.wrong.sum()/k,delta_lo=np.quantile(diff,.025),delta_hi=np.quantile(diff,.975))
    matches.append(rec)
 return pd.DataFrame(summary),pd.DataFrame(curves),pd.DataFrame(matches)
def run():
 ledger=pd.read_csv(P/'r03_intake_days.csv');reg=pd.read_csv(P/'r03_regimes.csv')
 df,audit=process(ledger,reg);df.to_csv(P/'r03_decisions.csv',index=False)
 (P/'r03_fit.json').write_text(json.dumps(audit,indent=2)+'\n');summ,curve,match=metrics(df)
 for a,n in [(summ,'summary'),(curve,'risk_coverage'),(match,'matched_issuance')]:a.to_csv(P/f'r03_{n}.csv',index=False)
 print(summ[(summ.gate=='main')&(summ.scale=='daily')].to_string(index=False));print(match.to_string(index=False))
if __name__=='__main__':run()
