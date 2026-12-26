"""Independent rational subset oracle and transformed LP verification of box extrema."""
import json,random,itertools
from fractions import Fraction as F
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from erir import solve,oracle,joint_box,classify
R=random.Random(74013)
def lp_oracle(d1,d2,A,V):
    # variable x=p, t=1/(D1+D2), z=y, h=target residual
    dl,du=map(float,d1);el,eu=map(float,d2);al,au=map(float,A)
    M=[[-1,dl,0,0],[1,-du,0,0],[1,el,0,0],[-1,-eu,0,0],[0,al,-1,0],[0,-au,1,0]]
    B=[0,0,1,-1,0,0]
    bounds=[(0,1),(0,None),(None,None),(None,None)]
    def f(c,m,b): 
        v=linprog(c,A_ub=m,b_ub=b,bounds=bounds,method='highs');assert v.success
        return v.fun
    # possible min/max over vertices; independent LP per vertex 
    Ap=[];Bp=[]
    for u,s in V:
        co=[-float(u-s),0,1,0]
        Ap.append(f(co,M,B)-float(s));Bp.append(-f([-x for x in co],M,B)-float(s))
    Ag=-f([0,0,0,-1],M+[[float(u-s),0,-1,1] for u,s in V],B+[-float(s) for u,s in V])
    Bg=f([0,0,0,1],M+[[-float(u-s),0,1,-1] for u,s in V],B+[float(s) for u,s in V])
    return min(Ap),max(Bp),Ag,Bg
def main():
    signed=rev=pert=0; maxerr=0.;lp=0;cls=0;sample=0
    for _ in range(1000):
        n=R.randrange(2,11);I=[(F(R.randint(-25,25),9),F(R.randint(-25,25),9)) for _ in range(n)]
        rev+=sum(a>b for a,b in I)
        prev=None
        for r in range(n):
            s,w,c=solve(I,r); assert (s,w)==oracle(I,r)
            assert prev is None or w<=prev;prev=w;signed+=1
            e=F(1,27);J=[(a+R.choice([-e,0,e]),b+R.choice([-e,0,e])) for a,b in I]
            assert abs(solve(J,r)[1]-w)<=e;pert+=1
    for _ in range(240):
        d1=(F(R.randint(1,10)),F(R.randint(11,20)));d2=(F(R.randint(1,10)),F(R.randint(11,20)))
        A=tuple(sorted((F(R.randint(-20,40)),F(R.randint(-20,40)))))
        V=tuple((F(R.randint(0,10),10),F(R.randint(0,10),10)) for i in range(R.randint(1,6)))
        P,G=joint_box(d1,d2,A,V)
        exact=np.array([float(x) for x in P+G]);num=np.array(lp_oracle(d1,d2,A,V))
        maxerr=max(maxerr,float(abs(exact-num).max()));assert np.max(abs(exact-num))<1e-8;lp+=1
        for j in range(12):
            a,w=F(R.randint(-20,20),10),F(R.randint(0,10),10);c=classify(P,G,a,w)
            for i in range(20):
                x=d1[0]+(d1[1]-d1[0])*F(R.randrange(101),100);z=d2[0]+(d2[1]-d2[0])*F(R.randrange(101),100)
                y=(A[0]+(A[1]-A[0])*F(R.randrange(101),100))/(x+z);p=x/(x+z)
                L=min(p*u+(1-p)*v for u,v in V);U=max(p*u+(1-p)*v for u,v in V)
                inside=L+a-w<=y<=U+a+w
                if c=='guaranteed':assert inside
                if c=='impossible':assert not inside
                sample+=1
            cls+=1
    z=dict(signed_budget_oracle=signed,reversed_input_constraints=rev,perturbation_checks=pert,independent_lp_boxes=lp,max_lp_error=maxerr,classification_checks=cls,sampled_states=sample)
    print(json.dumps(z,indent=2));(Path(__file__).resolve().parents[1]/'results'/'erir_qa.json').write_text(json.dumps(z,indent=2))
if __name__=='__main__':main()
