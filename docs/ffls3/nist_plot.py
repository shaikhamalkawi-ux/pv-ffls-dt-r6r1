import csv
import matplotlib.pyplot as plt
import numpy as np
rows=[x for x in csv.DictReader(open('nist_predictions.csv')) if x['h']=='0.01' and x['scale']=='monthly']
x=np.arange(1,13);b=np.array([float(r['b']) for r in rows]);L,H,ML,MH=[np.array([float(r[k]) for r in rows]) for k in ['J_lo','J_hi','H_lo','H_hi']]
plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','pdf.fonttype':42});fig,ax=plt.subplots(figsize=(3.45,2.3));ax.fill_between(x,ML,MH,color='#E9AA6A',alpha=.45,label='Marginal');ax.fill_between(x,L,H,color='#007E83',alpha=.58,label='Joint');ax.plot(x,b,'o-',color='#173A57',ms=3,lw=1,label='Recorded');ax.axhline(.9,ls='--',lw=.8,color='black',label='0.90 threshold');ax.set(xlabel='2016 month',ylabel='AC / DC ratio',xticks=[1,3,5,7,9,11],ylim=(.82,.965));ax.legend(loc='lower center',ncol=2,fontsize=7,frameon=False);ax.grid(alpha=.18);fig.tight_layout(pad=.4);fig.savefig('nist_transfer.pdf');plt.close(fig)
