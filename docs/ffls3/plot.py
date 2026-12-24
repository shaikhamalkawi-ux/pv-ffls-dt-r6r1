import csv, matplotlib.pyplot as plt
a=list(zip(*[list(map(float,r)) for r in list(csv.reader(open('transfer.csv')))[1:]]))
fig,ax=plt.subplots(figsize=(5,2.65))
ax.fill_between(a[0],a[3],a[4],color='#b3e0d8',label='Input range')
for i,c,s,l in [(5,'#007066','-','Two rows'),(6,'#b65416','--','Least squares'),(2,'#142944','o','EIA')]:
    ax.plot(a[0],a[i],s,color=c,label=l)
ax.legend(ncol=2,fontsize=9,frameon=False,loc='upper right')
ax.set(xticks=a[0],xlabel='Month in 2026',ylabel='Growth factor',ylim=(1.1,1.34))
ax.spines[['right','top']].set_visible(False)
plt.tight_layout()
plt.savefig('transfer.pdf')
