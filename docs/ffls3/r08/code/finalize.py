"""Postprocess saved predictions only; no model fitting. Includes archived split-loss and policy sensitivity."""
from experiment import ROOT,IN,OUT,NAMES,load,summarize,bootstrap
from pathlib import Path
import pandas as pd, numpy as np,json
def main():
    new=pd.read_csv(OUT/'new_ledger.csv.gz')
    parts=[new[['cohort','mode','site','plant','day','method','y','lo','hi','threshold']].assign(plant=lambda x:x.plant.astype(str))]
    for name in NAMES:
        g=load(name);g['plant']=g.plant.astype(str)
        for mode in ['fixed','monthly']:
            b=pd.read_csv(IN/f'{name}_{mode}_baseline.csv')
            b=b.merge(g[['site','day','plant','y']],on=['site','day'],suffixes=('_old',''),validate='many_to_one')
            assert np.max(np.abs(b.y_old-b.y))<1e-10
            if mode=='monthly':
                t=new[(new.cohort==name)&(new['mode']==mode)&(new.method=='robust_r1')][['site','day','threshold']]
                b=b.merge(t,on=['site','day'],validate='many_to_one')
            b['cohort']=name;b['mode']=mode;parts.append(b[parts[0].columns])
    d=pd.concat(parts,ignore_index=True)
    assert not d.duplicated(['cohort','mode','site','day','method']).any()
    checks=[]
    for (name,mode),z in d.groupby(['cohort','mode']):
        keys=z.groupby('method').apply(lambda x:set(zip(x.site,x.day)),include_groups=False)
        assert all(x==keys.iloc[0] for x in keys)
        checks.append(dict(cohort=name,mode=mode,methods=len(keys),matched_days=len(keys.iloc[0])))
    d,s=summarize(d);bootstrap(d)
    policies=[]
    for cap in [1,3,5]:
        z=d.copy();z['issued']=z.issued&(z.width<=cap/100+1e-12);z['wrong']=z.wrong&z.issued
        q=z.groupby(['cohort','mode','method']).agg(n=('y','size'),issued=('issued','sum'),wrong=('wrong','sum')).reset_index();q['cap_pp']=cap;policies.append(q)
    pd.concat(policies).to_csv(OUT/'policy_sensitivity.csv',index=False)
    print(json.dumps({'date_checks':checks,'all_aligned_prediction_rows':len(d),'policy_rows':sum(len(p) for p in policies)},indent=2))
if __name__=='__main__':main()
