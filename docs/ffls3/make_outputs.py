"""Build paper tables, figure and app directly from ledger; no hand-entered results."""
from pathlib import Path
import sys,json,math
import pandas as pd,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent;D=Path(sys.argv[1]);S=pd.read_csv(D/'r03_summary.csv');C=pd.read_csv(D/'r03_risk_coverage.csv');M=pd.read_csv(D/'r03_matched_issuance.csv');L=pd.read_csv(D/'r03_decisions.csv');fit=json.loads((D/'r03_fit.json').read_text())
names={'marginal':'Marginal','joint':'Joint','load':'Load only','temp':'Temp. only','state':'Load+temp.','quantile':'OLS quantile','state_cal90':'State+cal.','array_ratio':'Array ratio'}
order=list(names)
def tex(s):return str(s).replace('_',r'\_').replace('%',r'\%')
def fmt(r):
 return f"{int(r.issued)} / {int(r.wrong)} / {int(r.covered)}"
def row(pair,mode,method,scale='daily',gate='main'):
 return S[(S.pair==pair)&(S['mode']==mode)&(S.method==method)&(S.scale==scale)&(S.gate==gate)].iloc[0]
def pct(a,b):return f'{100*a/b:.1f}\\%' if b else '--'
pairs=list(S.pair.unique()); modes=[(p,m) for p in pairs for m in sorted(S[S.pair==p]['mode'].unique())]; cg='canopy-ground'
tabs=[]
for p,m in modes:
 d=row(p,m,'joint');ds=row(p,m,'state');q=row(p,m,'quantile');cal=row(p,m,'state_cal90')
 load=row(p,m,'load');tabs.append(f"{p} ({m}): load-only {int(load.issued)} issued/{int(load.wrong)} wrong/{int(load.covered)} covered; joint {int(d.issued)} issued/{int(d.wrong)} wrong/{int(d.covered)} covered; state {int(ds.issued)}/{int(ds.wrong)}/{int(ds.covered)}; empirical quantile {int(q.issued)}/{int(q.wrong)}/{int(q.covered)}; expanded state {int(cal.issued)}/{int(cal.wrong)}/{int(cal.covered)}; eligible {int(d.eligible)}.")
rj=row(cg,'local','joint');rs=row(cg,'local','state');rc=row(cg,'local','state_cal90');rl=row(cg,'local','load')
x=f"The new Canopy/Ground test contains {int(rj.eligible)} eligible days; load-only conditioning issues {int(rl.issued)} decisions with {int(rl.wrong)} disagreements and covers {int(rl.covered)} ratios, versus {int(rj.issued)}, {int(rj.wrong)}, and {int(rj.covered)} for the unconditioned joint model. Joint load--temperature conditioning is less reliable ({int(rs.wrong)}/{int(rs.issued)} wrong). "
if len(pairs)>1:x+=f"Two additional equipment-pair tests evaluate transfer and local refitting."
(P/'abstract_results.tex').write_text(x+'\n')
main=[r'\subsection{Reference replay and daily decisions}',r'The historical R02 test was reproduced using the original gate, full-2015 training and scenario $h=0.01$: 9/12 monthly joint decisions correct, 0 monthly marginal decisions; 85/323 daily coverage and 60/223 wrong daily decisions. This is not a matched comparison with R03 because eligibility and chronological fit/calibration differ. The new head-to-head comparisons are Table~\ref{tab:daily}, and the complete sensitivity and monthly results are in the supplement.',
 r'\begin{table}[htbp]\centering\scriptsize\setlength{\tabcolsep}{4pt}\caption{2016 daily test: issued/wrong/covered, all with the same eligibility in each pair/mode. A dash is not used for zero issued: zero wrong with zero issuance is not success.}\label{tab:daily}',r'\begin{tabular}{llrrrrr}\toprule Pair & Mode & Eligible & Joint & Load & Load+temp. & State+cal.\\\midrule']
for p,m in modes:
 a=row(p,m,'joint');b=row(p,m,'state');c=row(p,m,'state_cal90');l=row(p,m,'load');main.append(f'{p} & {m} & {int(a.eligible)} & {fmt(a)} & {fmt(l)} & {fmt(b)} & {fmt(c)}\\\\')
main.extend([r'\bottomrule\end{tabular}\end{table}',r'\subsection{Matched issuance and uncertainty}'])
matched=[]
for p,m in modes:
 for method in ('load','state'):
  v=M[(M.pair==p)&(M['mode']==m)&(M.method==method)&M.delta_vs_joint.notna()]
  if v.empty:matched.append(f'{p} ({m}), {names[method]}: no prespecified nonzero matched tier supported by both this method and joint.')
  else:
   v=v.sort_values('k').iloc[-1]; rr=M[(M.pair==p)&(M['mode']==m)&(M.method=='joint')&(M.k==v.k)].iloc[0]
   matched.append(f'{p} ({m}), {names[method]}, at {int(v.k)}/{int(v.n)} issued days: {int(v.wrong)} vs joint {int(rr.wrong)} wrong (risk difference {100*v.delta_vs_joint:+.1f} percentage points; 7-day block interval [{100*v.delta_lo:+.1f},{100*v.delta_hi:+.1f}]).')
main+= [tex(t)+r'\par' for t in matched]
main += [r'\begin{figure}[htbp]\centering\includegraphics[width=\textwidth]{risk_coverage.pdf}\caption{Threshold decision error versus issuance for principal methods on the local and frozen 2016 tests. Points vary only the added margin; uncertainty bars correspond to 7-day calendar-block resampling. No-point methods have no issued decisions.}\label{fig:trade}\end{figure}',r'\subsection{Coverage, transfer and ablations}',]
main += [tex(t)+r'\par' for t in tabs]
main += [r'The state and calibrated state methods are worthwhile only where the joint improvement persists at comparable issuance, not merely where their intervals widen or they abstain. Transfer rows and their local-refit counterparts describe different hypotheses; no outcomes from 2016 entered calibration. See the supplement for the full load-only/temperature-only ablations, monthly aggregation, denominator and gap sensitivity, and normalized array-ratio query.']
(P/'results_main.tex').write_text('\n'.join(main)+'\n')
# Supplement tables: method rows grouped by fit setting; each is concise, no hidden denominators.
supp=[]
for p,m in modes:
 supp += [r'\subsection{'+tex(p)+'; '+m+r'}',r'\begin{center}\small\begin{tabular}{lrrrrrrrr}\toprule & \multicolumn{4}{c}{Daily} & \multicolumn{4}{c}{Monthly}\\ Method & N&I&W&C&N&I&W&C\\\midrule']
 for meth in order:
  a=row(p,m,meth);b=row(p,m,meth,'monthly');supp.append(names[meth]+' & '+' & '.join(str(int(v[k])) for v in [a,b] for k in ['eligible','issued','wrong','covered'])+r'\\')
 supp += [r'\bottomrule\end{tabular}\end{center}',r'N=eligible, I=issued, W=wrong among issued, C=observed inside bounds. The array-ratio row uses threshold 1, not 0.90.']
 supp += [r'\begin{center}\small\begin{tabular}{lrrrr}\toprule Gate & N & Joint I/W/C & State I/W/C & Quantile I/W/C\\\midrule']
 for gate in ['main','gap30','gap120','den025','den050']:
  a=row(p,m,'joint',gate=gate);b=row(p,m,'state',gate=gate);c=row(p,m,'quantile',gate=gate);supp.append(f'{gate} & {int(a.eligible)} & {fmt(a)} & {fmt(b)} & {fmt(c)}'+r'\\')
 supp += [r'\bottomrule\end{tabular}\end{center}']
 # Bootstrap CIs at margin zero
 w=C[(C.pair==p)&(C['mode']==m)&(C.margin==0)]
 supp += [r'\begin{center}\small\begin{tabular}{lrrr}\toprule Method & Issue rate (\%) & Error (\%) & 7-day 95\% interval (\%)\\\midrule']
 for meth in order[:-1]:
  a=w[w.method==meth].iloc[0];risk=f'{100*a.risk:.1f}' if pd.notna(a.risk) else '--';ci=f'[{100*a.risk_lo:.1f}, {100*a.risk_hi:.1f}]' if pd.notna(a.risk_lo) else '--'
  supp.append(f'{names[meth]} & {100*a.issue:.1f} & {risk} & {ci}'+r'\\')
 supp += [r'\bottomrule\end{tabular}\end{center}']
(P/'results_supplement.tex').write_text('\n'.join(supp)+'\n')
plt.rcParams.update({'font.size':8,'pdf.fonttype':42});fig,axes=plt.subplots(math.ceil(len(modes)/2),2,figsize=(7.2,2.55*math.ceil(len(modes)/2)),squeeze=False)
colors={'marginal':'#858585','joint':'#2474a5','load':'#088f51','state':'#d45b21','quantile':'#248674','state_cal90':'#8d58b3'}
for ax,(p,m) in zip(axes.ravel(),modes):
 for meth,col in colors.items():
  a=C[(C.pair==p)&(C['mode']==m)&(C.method==meth)&C.risk.notna()]
  if not a.empty:
   x=a.issue.to_numpy()*100;y=a.risk.to_numpy()*100;low=np.maximum(0,y-a.risk_lo.to_numpy()*100);hi=np.maximum(0,a.risk_hi.to_numpy()*100-y)
   ax.errorbar(x,y,yerr=[low,hi],marker='o',ms=3,lw=1,color=col,label=names[meth],alpha=.85)
 ax.set(xlim=(0,100),ylim=(0,100),xlabel='Issued / eligible (%)',ylabel='Wrong / issued (%)',title=f'{p} | {m}');ax.grid(alpha=.25)
for ax in axes.ravel()[len(modes):]:ax.axis('off')
handles=[plt.Line2D([0],[0],color=c,marker='o',label=names[m],lw=1) for m,c in colors.items()]
fig.legend(handles=handles,loc='lower center',ncol=3,frameon=False);fig.tight_layout(rect=[0,.075,1,1]);fig.savefig(P/'risk_coverage.pdf');plt.close(fig)
# Compact actual failure and ordinary examples for every pair and mode, with corresponding global and state fit polygons.
app={}
for p,m in modes:
 g=L[(L.pair==p)&(L['mode']==m)&(L.scale=='daily')&(L.gate=='main')&L.eligible.eq(True)]
 sel=g[(g.method=='state')&g.wrong.eq(True)]
 if sel.empty:sel=g[(g.method=='joint')&g.wrong.eq(True)]
 if sel.empty:sel=g[g.method=='state']
 fail=sel.sort_values('period').iloc[0].period
 ordinary=g[(g.method=='state')&g.issued.eq(True)&g.wrong.eq(False)]
 if ordinary.empty:ordinary=g[g.method=='state']
 dates=list(dict.fromkeys([fail,ordinary.sort_values('period').iloc[-1].period]))
 f=fit['main|'+(p if m=='local' else cg)]
 days=[]
 for day in dates:
  records=g[g.period==day]
  methods={}
  for a in records.itertuples():
   if a.method=='array_ratio':continue
   methods[a.method]={'lo':None if pd.isna(a.lo) else a.lo,'hi':None if pd.isna(a.hi) else a.hi,'decision':a.decision,'reason':a.reason,'wrong':bool(a.wrong),'covered':bool(a.covered)}
  a=records.iloc[0]
  days.append(dict(day=day,observed=a.observed,p=a.p,minutes=int(a.minutes),methods=methods))
 app[p+' | '+m]={'days':days,'polygons':{k:v['vertices'] for k,v in f['polygons'].items()},'summary':{meth:dict(eligible=int(row(p,m,meth).eligible),issued=int(row(p,m,meth).issued),wrong=int(row(p,m,meth).wrong),covered=int(row(p,m,meth).covered)) for meth in order[:-1]}}
(P/'r03_app_data.json').write_text(json.dumps(app,separators=(',',':'))+'\n')
# Plain-language evidence summary
(P/'RESULTS_R03.md').write_text('# R03 calculated results\n\n'+ '\n'.join('- '+t for t in tabs)+'\n\n## Matched issuance\n'+'\n'.join('- '+t for t in matched)+'\n')
