from pathlib import Path
import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[1];O=R/'overleaf';S=R/'results'
s=pd.read_csv(S/'summary.csv'); b=pd.read_csv(S/'paired_block_bootstrap.csv')
names={'brazil':'Brazil','california':'California','direct':'Nevada','pvdb':'PVDB','solarmagix':'SolarMagix','solarmagix_guard':'SolarMagix (guard)'}
primary=list(names)[:5];methods=['minimum_repair','robust_r1','robust_r2','robust_r4','CQR_14_14','local_loss','past_selector']
label=['Full','Robust 1','Robust 2','Robust 4','CQR','Local loss','Selector']
def data(co,mode,m):return s[(s.cohort==co)&(s['mode']==mode)&(s.method==m)].iloc[0]
def esc(x):return str(x).replace('_',r'\_')
def line(x):return ' & '.join(x)+r' \\'+'\n'
with (O/'primary_table.tex').open('w') as f:
 f.write(r'\begin{tabular}{llrrrrrrr}\toprule'+'\n'+line(['Cohort','Schedule']+label)+r'\midrule'+'\n')
 for co in primary:
  for mo in ['fixed','monthly']:
   vals=[f'{z.coverage*100:.1f}/{z.score10*100:.2f}' for z in [data(co,mo,m) for m in methods]]
   f.write(line([names[co],mo]+vals))
 f.write(r'\bottomrule\end{tabular}'+'\n')
fig,ax=plt.subplots(2,2,figsize=(7.4,4.5),layout='constrained')
colors=['#0072B2','#D55E00','#009E73','#CC79A7','#444444']
for i,mode in enumerate(['fixed','monthly']):
 for j,co in enumerate(primary):
  f=data(co,mode,'minimum_repair');x=[data(co,mode,'robust_r'+str(r)) for r in [1,2,4]]
  ax[i,0].plot([0,1,2,4],[1]+[z.score10/f.score10 for z in x],marker='o',ms=4,lw=1.3,color=colors[j],label=names[co])
  ax[i,1].plot([0,1,2,4],[0]+[(z.coverage-f.coverage)*100 for z in x],marker='o',ms=4,lw=1.3,color=colors[j])
 ax[i,0].set_yscale('log');ax[i,0].axhline(1,color='0.65',ls='--',lw=.8);ax[i,1].axhline(0,color='0.65',ls='--',lw=.8)
 ax[i,0].set_ylabel('Score ratio to full');ax[i,1].set_ylabel('Containment change (pp)')
 for a in ax[i]:a.set_xticks([0,1,2,4]);a.grid(alpha=.15);a.set_xlabel('Allowed misses r');a.tick_params(labelsize=8)
 ax[i,0].set_title(mode.capitalize()+' — score',fontsize=10);ax[i,1].set_title(mode.capitalize()+' — containment',fontsize=10)
ax[0,0].legend(fontsize=7,loc='lower left',frameon=False)
fig.savefig(O/'repair_path.pdf');plt.close(fig)
with (O/'supp_tables.tex').open('w') as f:
 for co,n in names.items():
  f.write((r'\clearpage' if co in ['brazil','direct','solarmagix'] else '')+r'\subsubsection*{'+n+'}\n'+r'\begin{center}\small\begin{tabular}{llrrrrrrrr}\toprule'+'\n')
  f.write(line(['Mode','Method','n','Cov.','Width','$S_{.05}$','$S_{.1}$','$S_{.2}$','Issued','Wrong'])+r'\midrule'+'\n')
  for z in s[s.cohort==co].itertuples():
   f.write(line([z.mode,esc(z.method),str(z.n),f'{100*z.coverage:.1f}',f'{100*z.width:.2f}',f'{100*z.score05:.2f}',f'{100*z.score10:.2f}',f'{100*z.score20:.2f}',str(z.issued),str(z.wrong)]))
  f.write(r'\bottomrule\end{tabular}\end{center}'+'\n')
with (O/'boot_table.tex').open('w') as f:
 f.write(r'\begin{tabular}{llrrrr}\toprule'+'\n'+line(['Cohort','Mode','Blocks','Difference','2.5\%','97.5\%'])+r'\midrule'+'\n')
 for z in b[(b.days_per_block==14)&(b.method=='robust_r1')].itertuples():
  f.write(line([names[z.cohort],z.mode,str(z.n_blocks),f'{100*z.estimate:.3f}',f'{100*z.lo:.3f}',f'{100*z.hi:.3f}']))
 f.write(r'\bottomrule\end{tabular}'+'\n')
