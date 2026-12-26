import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path(__file__).resolve().parents[1]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.5,'axes.labelweight':'bold','axes.edgecolor':'#20252c','axes.linewidth':1.1,'xtick.color':'#20252c','ytick.color':'#20252c','pdf.fonttype':42})
d=pd.read_csv(P/'results/portugal_certificates.csv')
s=pd.read_csv(P/'results/portugal_summary.csv')
fig,axs=plt.subplots(1,2,figsize=(7.3,3.0),layout='constrained')
for mode,ls in [('fixed','--'),('rolling','-')]:
    g=d[d['mode']==mode].groupby('delta')[['possible_dilation','point_dilation','guaranteed_dilation']].mean()*100
    for col,lab,c,marker in [('possible_dilation','Possible','#0072B2','o'),('point_dilation','Point','#555555','s'),('guaranteed_dilation','Guaranteed','#A33B1C','^')]:
        axs[0].plot(100*g.index,g[col],ls=ls,color=c,marker=marker,linewidth=1.8,markersize=4,label=lab+' / '+mode)
axs[0].set(xlabel='Relative channel radius (%)',ylabel='Mean added dilation (pp)',title='(a) Exact commissioning frontier')
axs[0].grid(axis='y',alpha=.18);axs[0].set_xticks([.25,.5,1]);axs[0].legend(fontsize=7.1,ncols=2,loc='upper center',bbox_to_anchor=(.5,-.27),frameon=False)
x=np.arange(6)
seq=[('fixed','P0.005'),('fixed','r1'),('fixed','G0.005'),('rolling','P0.005'),('rolling','r1'),('rolling','G0.005')]
bottom=np.zeros(6)
for cat,lab,col,h in [('guaranteed','Guaranteed','#176B71',''),('ambiguous','Ambiguous','#E5B867','//'),('impossible','Impossible','#A33B1C','xx')]:
    v=np.array([s[(s['mode']==md)&(s.method==m)][cat].iloc[0] for md,m in seq])/732*100
    axs[1].bar(x,v,bottom=bottom,label=lab,color=col,hatch=h,edgecolor='#333333',linewidth=.55);bottom+=v
axs[1].set_xticks(x,['P','Point\nFixed','G','P','Point\nRolling','G']);axs[1].set_ylim(0,100);axs[1].set_ylabel('Test pair-days (%)');axs[1].set_title('(b) Joint-box test status at 0.5%')
axs[1].axvline(2.5,color='#666',lw=.8,ls=':')
axs[1].legend(loc='upper center',bbox_to_anchor=(.5,-.27),ncols=3,frameon=False,fontsize=7.5)
(P/'overleaf').mkdir(exist_ok=True);(P/'report').mkdir(exist_ok=True)
fig.savefig(P/'overleaf/portugal_frontier.pdf',bbox_inches='tight');fig.savefig(P/'report/portugal_frontier.png',dpi=180,bbox_inches='tight')
