"""R01. Python 3.9+, standard library. Run beside eia.csv."""
from itertools import product,combinations
from statistics import mean,median
import csv
def bounds(box,z):
    p,q,b,c=box
    if max(p)>=min(q) and max(q)>=min(p):return None
    v=[d+(z-i)*(e-d)/(j-i) for i,j,d,e in product(*box)]
    return min(v),max(v)
pv=[(.5599189509,.5829181333,.5994725884),(.3167777017,.3413565221,.3608617504),(.9529656413,.9561783139,.9588014057),(.9611794085,.9638788903,.9661525294)]
def cut(alpha):
    return [(l+alpha*(m-l),h+alpha*(m-h)) for l,m,h in pv]
for a in [0,.5,1]:
    print(a,[bounds(cut(a),z) for z in (1,0,.45)])
data=[list(map(int,r)) for r in list(csv.reader(open('eia.csv')))[1:]]
assert len(data)==34 and all((y,m)==(2024+i//12,i%12+1) and abs(u+s-t)<=1 for i,(y,m,u,s,t) in enumerate(data))
print('rounding',sum(u+s!=t for y,m,u,s,t in data))
X=[u/(u+s) for y,m,u,s,t in data]
Y=[b[-1]/a[-1] for a,b in zip(data,data[12:])]
def pair(i,j,r,h=.01):
    return [(x-d,x+d) for x,d in zip((X[i],X[j],Y[i],Y[j]),(r,r,h,h))]
def width(v):return v[1]-v[0]
with open('pairs.csv','w') as f:
    w=csv.writer(f);w.writerow('radius,i,j,gap,status,query_width,box_width'.split(','))
    for r in [0,.001,.0025,.005,.01]:
        A=[];B=[];pos=0
        for i,j in combinations(range(12),2):
            box=pair(i,j,r);u=bounds(box,1);s=bounds(box,0)
            row=[r,i+1,j+1,abs(X[i]-X[j])]
            if u is None:w.writerow(row+['singular','','']);continue
            ok=min(u[0],s[0])>0;pos+=ok
            z=mean(X[:12]);a=width(bounds(box,z));b=z*width(u)+(1-z)*width(s)
            assert a<=b+1e-10
            A.append(a);B.append(b/a);w.writerow(row+['positive' if ok else 'sign-risk',a,b])
        print(r,len(A),pos,median(A),median(B))
i,j=min(range(12),key=X.__getitem__),max(range(12),key=X.__getitem__)
print(i,j,X[i],X[j],Y[i],Y[j],min(X[12:22]),max(X[12:22]),mean(X[:12]))
m=mean(X[:12]);n=mean(Y[:12]);k=sum((x-m)*(y-n) for x,y in zip(X[:12],Y))/(sum((x-m)**2 for x in X[:12]))
with open('transfer.csv','w') as f:
    w=csv.writer(f);w.writerow('month,share,observed,lo,hi,pair,ols,mean,persistence'.split(','))
    rows=[]
    for t in range(12,22):
        z=X[t];l,h=bounds(pair(i,j,.0025),z)
        rows.append([t-11,z,Y[t],l,h,bounds(pair(i,j,0,0),z)[0],n+k*(z-m),n,1])
    w.writerows(rows)
    print('MAE',[mean(abs(t[c]-t[2]) for t in rows) for c in range(5,9)],'inside',sum(t[3]<=t[2]<=t[4] for t in rows))
    print('range',min(Y[:12]),max(Y[:12]),min(Y[12:]),max(Y[12:]),'below',sum(t[2]<t[3] for t in rows))
print('anchor endpoints',bounds(pair(i,j,.0025),1),bounds(pair(i,j,.0025),0))
print('external',sum(z>X[j] for z in X[12:22]))
for x in [0,1]:print('ols',x,n+k*(x-m))
for d in [0,1]:
    a=[abs(x-d) for x in X[:12]]
    beta=sum(x*y for x,y in zip(a,Y))/sum(x*x for x in a)
    print('boundary',d,beta,sum((x*beta-y)**2 for x,y in zip(a,Y)),mean(abs(abs(z-d)*beta-y) for z,y in zip(X[12:],Y[12:])))
for r in [0,.001,.0025,.005,.01]:
    P=[pair(a,b,r) for a,b in combinations(range(12),2)]
    P=[v for v in P if bounds(v,0) and min(bounds(v,x)[0] for x in (0,1))>0]
    def outer(v,z):
        return [z*u+(1-z)*s for u,s in zip(bounds(v,1),bounds(v,0))]
    print('positive',r,median(width(outer(v,m))/width(bounds(v,m)) for v in P),sum(bounds(v,m)[0]>1 for v in P),sum(outer(v,m)[0]>1 for v in P))
