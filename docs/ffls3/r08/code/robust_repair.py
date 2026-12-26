"""Exact robust interval transport on represented decimal endpoints (CC0)."""
from fractions import Fraction as F
from heapq import heappush, heapreplace
from itertools import combinations
import random

def residuals(y,lo,hi):
    return [(F(str(v))-F(str(u)),F(str(v))-F(str(l))) for v,l,u in zip(y,lo,hi)]

def solve(intervals,r=0):
    """Min w, then min |a|, then smaller a; retain >=k-r constraints.
    O(k log k) heap scan; arithmetic exact for supplied Fraction endpoints."""
    n=len(intervals); m=n-r
    if not 1<=m<=n or any(a>b for a,b in intervals): raise ValueError('invalid budget or interval')
    ordered=sorted(intervals); h=[]; best=None
    for A,B in ordered:
        if len(h)<m: heappush(h,B)
        elif B>h[0]: heapreplace(h,B)
        if len(h)<m: continue
        Bm=h[0]; w=max(F(0),(A-Bm)/2)
        a=min(max(F(0),A-w),Bm+w)
        key=(w,abs(a),a)
        if best is None or key<best: best=key
    w,_,a=best
    kept=sum(x-w<=a<=z+w for x,z in intervals)
    assert kept>=m
    return a,w,kept

def exhaustive(intervals,r=0):
    best=None
    for S in combinations(intervals,len(intervals)-r):
        A=max(x for x,z in S);B=min(z for x,z in S)
        w=max(F(0),(A-B)/2);a=min(max(F(0),A-w),B+w)
        key=(w,abs(a),a)
        if best is None or key<best:best=key
    w,_,a=best
    return a,w

def influence(intervals):
    """O(k) deletion diagnostics for untrimmed repair, incl. Hausdorff change."""
    n=len(intervals)
    if n<2:raise ValueError('need two intervals')
    A=max(x for x,z in intervals);B=min(z for x,z in intervals)
    w=max(F(0),(A-B)/2);a=min(max(F(0),A-w),B+w)
    ia=[i for i,(x,z) in enumerate(intervals) if x==A]
    ib=[i for i,(x,z) in enumerate(intervals) if z==B]
    secondA=max((x for i,(x,z) in enumerate(intervals) if i!=ia[0]),default=A)
    secondB=min((z for i,(x,z) in enumerate(intervals) if i!=ib[0]),default=B)
    ans=[]
    for i in range(n):
        Ak=secondA if len(ia)==1 and i==ia[0] else A
        Bk=secondB if len(ib)==1 and i==ib[0] else B
        wk=max(F(0),(Ak-Bk)/2)
        ak=min(max(F(0),Ak-wk),Bk+wk)
        da=abs(a-ak);dw=w-wk
        ans.append((da,dw,da+dw))
    return ans

def verify():
    rng=random.Random(91732);cases=0;deletions=0
    for _ in range(1200):
        n=rng.randint(2,9)
        I=[]
        for j in range(n):
            x=F(rng.randint(-20,20),7);z=x+F(rng.randint(0,20),7);I.append((x,z))
        prev=None
        for r in range(n):
            a,w,c=solve(I,r)
            assert (a,w)==exhaustive(I,r)
            assert prev is None or w<=prev
            prev=w;cases+=1
        a,w,_=solve(I);d=influence(I)
        assert sum(q[2]>0 for q in d)<=2
        for j,(da,dw,H) in enumerate(d):
            aa,ww,_=solve(I[:j]+I[j+1:])
            assert (da,dw,H)==(abs(a-aa),w-ww,abs(a-aa)+w-ww)
            deletions+=1
    return {'exhaustive_budget_cases':cases,'deletion_checks':deletions,'random_interval_sets':1200}
if __name__=='__main__': print(verify())
