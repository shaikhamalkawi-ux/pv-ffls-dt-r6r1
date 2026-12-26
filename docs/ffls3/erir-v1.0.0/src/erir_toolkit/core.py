"""Exact Robust Interval Repair (ERIR), rational arithmetic; CC0 original code.
Public API: solve, signed_residuals, joint_box, classify. No fitted model required.
"""
from fractions import Fraction as F
from heapq import heappush, heapreplace
from itertools import combinations
from functools import lru_cache
def Q(x): return x if isinstance(x,F) else F(str(x))
def solve(residuals,r=0):
    """Signed endpoints (a,b), possibly a>b: require a-w<=shift<=b+w.
    Global lexicographic optimum (w,abs(shift),shift); O(n log n)."""
    I=[(Q(a),Q(b)) for a,b in residuals]; n=len(I); m=n-r
    if not isinstance(r,int) or not 1<=m<=n: raise ValueError("require integer 0 <= r < n")
    h=[]; best=None
    for A,B in sorted(I):
        if len(h)<m: heappush(h,B)
        elif B>h[0]: heapreplace(h,B)
        if len(h)<m: continue
        w=max(F(0),(A-h[0])/2); s=min(max(F(0),A-w),h[0]+w)
        key=(w,abs(s),s)
        if best is None or key<best: best=key
    w,_,s=best; kept=sum(a-w<=s<=b+w for a,b in I); assert kept>=m
    return s,w,kept
def oracle(I,r):
    """Independent exhaustive subset certificate for small n."""
    best=None
    for S in combinations(I,len(I)-r):
        A=max(Q(a) for a,b in S); B=min(Q(b) for a,b in S)
        w=max(F(0),(A-B)/2)
        lo,hi=A-w,B+w
        s=lo if lo>0 else hi if hi<0 else F(0)
        z=(w,abs(s),s)
        if best is None or z<best:best=z
    return best[2],best[0]
def signed_residuals(L,U,ylo,yhi):
    """For a fixed closed base envelope [L,U], return possible and guaranteed
    shift constraints before dilation; not necessarily ordered for guaranteed."""
    L,U,ylo,yhi=map(Q,(L,U,ylo,yhi))
    if L>U or ylo>yhi:raise ValueError("unordered input bounds")
    return (ylo-U,yhi-L),(yhi-U,ylo-L)
@lru_cache(maxsize=32)
def _lines(vertices):
    V=tuple((Q(u)-Q(s),Q(s)) for u,s in vertices)
    if not V: raise ValueError("empty vertices")
    C=set()
    for m,b in V:
        for n,c in V:
            if m!=n:
                z=(c-b)/(m-n)
                if 0<=z<=1:C.add(z)
    return V,tuple(sorted(C))
def joint_box(d1,d2,atot,vertices):
    """Exact correlated share/response residual endpoints.
    d1,d2 positive closed DC ranges, atot signed AC sum interval.
    L(p), U(p) min/max affine vertex responses. Four exact rational endpoints.
    Not a probabilistic or metrological assertion.
    """
    dl,du=map(Q,d1);el,eu=map(Q,d2);al,au=map(Q,atot)
    if not 0<dl<=du or not 0<el<=eu or al>au:raise ValueError("invalid box")
    V,C=_lines(tuple(tuple(v) for v in vertices))
    p0=dl/(dl+eu); p1=du/(du+el)
    P={p0,p1,du/(du+eu),dl/(dl+el)}
    P.update(p for p in C if p0<=p<=p1)
    Ap=[];Bp=[];Ag=[];Bg=[]
    for p in P:
        t0=max(p/du,(1-p)/eu);t1=min(p/dl,(1-p)/el)
        assert t0<=t1
        yl=min(al*t0,al*t1);yu=max(au*t0,au*t1)
        v=[m*p+b for m,b in V];L=min(v);U=max(v)
        Ap.append(yl-U); Bp.append(yu-L); Ag.append(yu-U); Bg.append(yl-L)
    P=(min(Ap),max(Bp)); G=(max(Ag),min(Bg))
    assert P[0]<=G[0] and G[1]<=P[1]
    return P,G
def classify(P,G,s,w):
    s,w=Q(s),Q(w)
    if w<0:raise ValueError("negative dilation")
    if G[0]-w<=s<=G[1]+w:return "guaranteed"
    if P[0]-w<=s<=P[1]+w:return "ambiguous"
    return "impossible"
def relative_box(d1,a1,d2,a2,delta,vertices):
    d1,a1,d2,a2,e=map(Q,(d1,a1,d2,a2,delta))
    if not 0<=e<1:raise ValueError("relative radius must lie in [0,1)")
    def rng(x):return x-e*abs(x),x+e*abs(x)
    ai,ax=rng(a1);bi,bx=rng(a2)
    return joint_box(rng(d1),rng(d2),(ai+bi,ax+bx),vertices)
