"""Vectorized held-out evaluator and independently checked exact endpoint path.
Same frozen protocol as experiment_r03.py; exact rational fit and independent LP checks.
"""
from pathlib import Path
import sys,json,math,os
import numpy as np,pandas as pd
from experiment_r03 import fit_models,obs,sums,key,metrics,POW,TH,CAP,SEED,q90,bounds
P=Path(sys.argv[1] if len(sys.argv)>1 else 'fast').resolve()
def group_input(g,scale):
 a=g.copy()
 a['period']=a.day if scale=='daily' else a.day.str[:7]
 z=a.groupby(['period','load','thermal'],as_index=False)[POW+['minutes']].sum()
 z['den']=z.dc1+z.dc2
 return z
def query(g,models,kind):
 sub='joint' if kind=='marginal' else kind
 z=g.copy()
 z['state']=[key(r,sub) for r in z.itertuples()]
 z=z.groupby(['period','state'],as_index=False)[POW+['minutes','den']].sum()
 z['p']=z.dc1/z.den
 z['lo']=np.nan;z['hi']=np.nan
 for k,idx in z.groupby('state').groups.items():
  reg=models[sub].get(k)
  if reg is None:continue
  v=np.array([[float(u),float(s)] for _,verts,_ in reg for u,s in verts]);p=z.loc[idx,'p'].to_numpy()
  if not len(v):continue
  if kind=='marginal':
   lo=p*v[:,0].min()+(1-p)*v[:,1].min();hi=p*v[:,0].max()+(1-p)*v[:,1].max()
  else:
   q=p[:,None]*v[:,0]+(1-p[:,None])*v[:,1];lo=q.min(axis=1);hi=q.max(axis=1)
  z.loc[idx,'lo']=lo;z.loc[idx,'hi']=hi
 z['bad']=z.lo.isna()
 z['low']=z.lo*z.den;z['high']=z.hi*z.den
 result=z.groupby('period').agg(den=('den','sum'),low=('low','sum'),high=('high','sum'),bad=('bad','any'));result['lo']=result.low/result.den;result['hi']=result.high/result.den
 result.loc[result.bad,['lo','hi']]=np.nan
 return result[['lo','hi']]
def core(g):
 d=g.groupby('period')[POW+['minutes']].sum();d['p']=d.dc1/(d.dc1+d.dc2);d['b']=(d.ac1+d.ac2)/(d.dc1+d.dc2);return d
def fit(train):
 train=train.copy();f=train[train.day<'2015-09-01'];cal=train[(train.day>='2015-09-01')&(train.day<'2016')]
 models,audit=fit_models(f);fd=core(group_input(f,'daily'));cd=core(group_input(cal,'daily'))
 co=np.linalg.lstsq(np.c_[np.ones(len(fd)),fd.p],fd.b,rcond=None)[0]
 q1=q90(abs(cd.b-(co[0]+co[1]*cd.p)).tolist())
 j=query(group_input(cal,'daily'),models,'state').join(cd.b)
 excess=np.maximum.reduce([np.zeros(len(j)),j.lo-j.b,j.b-j.hi]);excess=excess[np.isfinite(excess)]
 q2=q90(excess.tolist())
 return models,co,q1,q2,dict(polygons=audit,fit_days=len(fd),cal_days=len(cd),cal_state_valid=len(excess),ols=co.tolist(),q_ols=q1,q_state=q2)
def compare_sample(reg,models,pred,kind):
 # Deterministic 12 dates for each gate/pair/mode/method checked against exact Fraction query.
 days=sorted(reg.day.unique()); choose=np.linspace(0,len(days)-1,12,dtype=int)
 n=0
 for i in choose:
  d=reg[reg.day==days[i]];res,reason=bounds(d,models,kind);v=pred.loc[days[i]]
  if res is None:assert v.isna().all()
  else:assert np.allclose(res,v[['lo','hi']].to_numpy(dtype=float),rtol=0,atol=1e-12)
  n+=1
 return n
def run():
 ledger=pd.read_csv(P/'r03_intake_days.csv');reg=pd.read_csv(P/'r03_regimes.csv')
 results=[];audits={};qa=0; nesting=0
 for gate in ledger.gate.unique():
  g=reg[reg.gate==gate];lg=ledger[ledger.gate==gate];fits={}
  for pair,d in g.groupby('pair'):
   fits[pair]=fit(d[d.day<'2016']);audits[gate+'|'+pair]=fits[pair][-1]
  base=fits['canopy-ground']
  for pair,d in g.groupby('pair'):
   for mode,fres in [('local',fits[pair])]+([('frozen',base)] if pair!='canopy-ground' else []):
    models,co,q1,q2,aud=fres;test=d[d.day>='2016'];xl=lg[(lg.pair==pair)&(lg.day>='2016')].copy()
    for scale in ('daily','monthly'):
     z=group_input(test,scale);obsd=core(z)
     if scale=='daily':labels=xl.day.tolist();elig=xl.set_index('day').eligible;reason=xl.set_index('day').reason
     else:
      labels=sorted(set(xl.day.str[:7]));cnt=xl.groupby(xl.day.str[:7]).eligible.sum()
      elig=cnt>=5;reason=pd.Series('fewer_than_5_eligible_days',index=labels)
     o=obsd.reindex(labels);e=elig.reindex(labels).fillna(False).astype(bool)
     pred={}
     for kind in ('marginal','joint','load','temp','state'):
      pred[kind]=query(z,models,kind)
      if scale=='daily':qa+=compare_sample(test,models,pred[kind],kind)
     m=pred['marginal'];j=pred['joint'];ok=m.lo.notna()&j.lo.notna()
     assert ((m.loc[ok,'lo']<=j.loc[ok,'lo']+1e-12)&(m.loc[ok,'hi']>=j.loc[ok,'hi']-1e-12)).all();nesting+=int(ok.sum())
     ols=co[0]+co[1]*o.p;pred['quantile']=pd.DataFrame({'lo':ols-q1 if q1 is not None else np.nan,'hi':ols+q1 if q1 is not None else np.nan},index=labels)
     pred['state_cal90']=pred['state'].copy()
     if q2 is None:pred['state_cal90'][:]=np.nan
     else:pred['state_cal90']['lo']-=q2;pred['state_cal90']['hi']+=q2
     a,b=pair.split('-');scale_r=(o.dc1/o.dc2)*(CAP[b]/CAP[a]);rtrue=(o.ac1/o.ac2)*(CAP[b]/CAP[a]);v=np.array([[float(u),float(s)] for _,vv,_ in models['joint'].get(('all',),[]) for u,s in vv])
     ratio_ok=len(v)>0 and v[:,1].min()>0
     pred['array_ratio']=pd.DataFrame({'lo':scale_r*(v[:,0]/v[:,1]).min() if ratio_ok else np.nan,'hi':scale_r*(v[:,0]/v[:,1]).max() if ratio_ok else np.nan},index=labels)
     for method,pp in pred.items():
      p=pp.reindex(labels);truth=rtrue if method=='array_ratio' else o.b;t=1 if method=='array_ratio' else TH
      pos=p.lo>t;neg=p.hi<t;issued=e&(pos|neg);wrong=issued&((pos&~(truth>t))|(neg&~(truth<t)));covered=e&p.lo.notna()&(truth>=p.lo)&(truth<=p.hi)
      dec=np.where(~e,'EXCLUDED',np.where(p.lo.isna(),'ABSTAIN',np.where(pos,'ABOVE',np.where(neg,'BELOW','UNRESOLVED'))))
      rs=np.where(~e,reason.reindex(labels),np.where(p.lo.isna(),'nonpositive_model_denominator' if method=='array_ratio' else 'insufficient_calibration' if method=='quantile' else 'untrained_state_or_empty_set',np.where(issued,'issued','straddles_threshold')))
      score=np.where(issued,np.where(pos,p.lo-t,t-p.hi),np.nan)
      res=pd.DataFrame(dict(gate=gate,pair=pair,mode=mode,scale=scale,period=labels,method=method,eligible=e.to_numpy(),reason=rs,decision=dec,p=o.p.where(e).to_numpy(),observed=truth.where(e).to_numpy(),lo=p.lo.where(e).to_numpy(),hi=p.hi.where(e).to_numpy(),score=score,issued=issued.to_numpy(),wrong=wrong.to_numpy(),covered=covered.to_numpy(),minutes=o.minutes.where(e).to_numpy(),dc1=o.dc1.where(e).to_numpy(),dc2=o.dc2.where(e).to_numpy()))
      results.append(res)
    print(gate,pair,mode,'done',flush=True)
 df=pd.concat(results,ignore_index=True);df.to_csv(P/'r03_decisions.csv',index=False)
 (P/'r03_fit.json').write_text(json.dumps(audits,indent=2)+'\n')
 s,c,m=metrics(df)
 for v,n in [(s,'summary'),(c,'risk_coverage'),(m,'matched_issuance')]:v.to_csv(P/f'r03_{n}.csv',index=False)
 qaout={'exact_Fraction_sample_endpoint_checks':qa,'joint_marginal_nesting':nesting,'branch_LP_fit_checks':sum(b['queries_LP_checks'] for a in audits.values() for b in a['polygons'].values()),'ledger_rows':len(df)}
 (P/'vector_qa.json').write_text(json.dumps(qaout,indent=2)+'\n');print(qaout);print(s[(s.gate=='main')&(s.scale=='daily')].to_string(index=False))
if __name__=='__main__':run()
