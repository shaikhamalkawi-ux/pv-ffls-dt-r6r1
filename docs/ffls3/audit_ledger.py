from pathlib import Path
import sys,json
import pandas as pd,numpy as np
P=Path(sys.argv[1])
d=pd.read_csv(P/'r03_decisions.csv');s=pd.read_csv(P/'r03_summary.csv');i=pd.read_csv(P/'r03_intake_days.csv');r=pd.read_csv(P/'r03_regimes.csv')
keys=['gate','pair','mode','scale','period','method'];assert not d.duplicated(keys).any()
e=d.eligible.eq(True);t=np.where(d.method=='array_ratio',1.,.9);lo=d.lo.to_numpy();hi=d.hi.to_numpy();o=d.observed.to_numpy()
issue=e&((lo>t)|(hi<t));wrong=issue&(((lo>t)&~(o>t))|((hi<t)&~(o<t)));cover=e&(lo<=o)&(o<=hi)
assert np.array_equal(issue,d.issued.eq(True));assert np.array_equal(wrong,d.wrong.eq(True));assert np.array_equal(cover,d.covered.eq(True))
assert (d.loc[e&d.lo.notna(),'lo']<=d.loc[e&d.lo.notna(),'hi']).all()
g=d.groupby(keys[:4]+['method'])[['eligible','issued','wrong','covered']].sum().reset_index().sort_values(keys[:4]+['method']).reset_index(drop=True)
g2=s[g.columns].sort_values(keys[:4]+['method']).reset_index(drop=True);pd.testing.assert_frame_equal(g,g2,check_dtype=False)
a=d[(d.scale=='daily')&(d.method=='joint')].merge(i.rename(columns={'day':'period'})[['gate','pair','period','eligible']],on=['gate','pair','period'],suffixes=('','_raw'),validate='many_to_one')
assert a.eligible.eq(a.eligible_raw).all()
# Recompute day ratio from state totals. Rounding at at most 6 state rows vs the aggregate sum, permit 8 micro-kW-minute.
g=r.groupby(['gate','pair','day'])[['dc1','dc2','ac1','ac2','minutes']].sum().reset_index()
y=i[i.eligible].merge(g,on=['gate','pair','day'],suffixes=('','_states'),validate='one_to_one'); assert len(y)==int(i.eligible.sum())
for k in ['dc1','dc2','ac1','ac2']:assert (y[k]-y[k+'_states']).abs().max()<=8
assert y.minutes.eq(y.minutes_states).all()
qa={'decision_records':len(d),'unique_keys':len(d),'eligible_result_rows':int(e.sum()),'independent_summary_rows':len(g2),'daily_eligibility_comparisons':len(a),'state_total_reconciled_days':len(y),'all_pass':True}
(P/'ledger_qa.json').write_text(json.dumps(qa,indent=2)+'\n');print(qa)
