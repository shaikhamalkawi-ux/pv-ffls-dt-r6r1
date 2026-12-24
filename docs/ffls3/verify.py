"""Independent rational check via Cramer's rule and threshold inequalities."""
from fractions import Fraction as F
import csv,itertools
D=[list(map(int,r)) for r in list(csv.reader(open('eia.csv')))[1:]]
X=[F(u,u+s) for y,m,u,s,t in D[:12]]
M=sum(X)/12
def rhs(i):return F(D[i+12][-1],D[i][-1])
def ends(x,r):return x-r,x+r
def solve(p,q,b,c):
    return (b*(1-q)-c*(1-p))/(p-q),(p*c-q*b)/(p-q)
R=list(csv.DictReader(open('pairs.csv')))
assert len(R)==330
for radius in sorted(set(r['radius'] for r in R),key=F):
    n=j=h=0
    for row in R:
        if row['radius']!=radius:continue
        a,b=int(row['i'])-1,int(row['j'])-1
        r=F(radius)
        if abs(X[a]-X[b])<=2*r:
            assert row['status']=='singular'
            continue
        v=[solve(*c) for c in itertools.product(ends(X[a],r),ends(X[b],r),ends(rhs(a),F(1,100)),ends(rhs(b),F(1,100)))]
        U,S=zip(*v)
        Y=[M*u+(1-M)*s for u,s in v]
        L=M*min(U)+(1-M)*min(S)
        H=M*max(U)+(1-M)*max(S)
        assert L<=min(Y)<=max(Y)<=H
        assert abs(float(max(Y)-min(Y))-float(row['query_width']))<1e-9
        assert abs(float(H-L)-float(row['box_width']))<1e-10*max(1,float(H-L))
        positive=min(U+S)>0
        assert positive==(row['status']=='positive')
        if positive:
            n+=1;j+=min(Y)>1;h+=L>1
    print(radius,n,j,h)
