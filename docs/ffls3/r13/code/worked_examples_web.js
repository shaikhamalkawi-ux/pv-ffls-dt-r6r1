/* R12 tutorial evaluator; original CC0 code. Requires the R11 ERIR Q API. */
(function(root){
'use strict';
const E=root.ERIR, Q=E.Q;
const q=x=>{if(x instanceof Q)return x;const s=String(x);if(/^-?\d+\/\d+$/.test(s)){const [n,d]=s.split('/');return new Q(BigInt(n),BigInt(d))}return Q.of(s)};
const zero=q(0),one=q(1),hundred=q(100);
const mul=(a,b)=>{a=q(a);b=q(b);return new Q(a.n*b.n,a.d*b.d)};
const div=(a,b)=>{a=q(a);b=q(b);return new Q(a.n*b.d,a.d*b.n)};
const min=(...xs)=>xs.reduce((a,b)=>a.cmp(b)<=0?a:b),max=(...xs)=>xs.reduce((a,b)=>a.cmp(b)>=0?a:b);
const turn=(vals)=>vals.map(q);
const inrange=(x,a,b)=>x.cmp(a)>=0&&x.cmp(b)<=0;
function relativeBox(d1,a1,d2,a2,delta,V){
 [d1,a1,d2,a2,delta]=turn([d1,a1,d2,a2,delta]);const rng=x=>[x.sub(mul(delta,x.abs())),x.add(mul(delta,x.abs()))];
 const [dl,du]=rng(d1),[el,eu]=rng(d2),[am,ap]=rng(a1),[bm,bp]=rng(a2),al=am.add(bm),au=ap.add(bp);
 if(dl.cmp(zero)<=0||el.cmp(zero)<=0||delta.cmp(zero)<0||delta.cmp(one)>=0)throw Error('Invalid uncertainty box');
 const p0=div(dl,dl.add(eu)),p1=div(du,du.add(el));
 const bpSet=[p0,p1,div(du,du.add(eu)),div(dl,dl.add(el))];
 const lines=V.map(([u,s])=>[u.sub(s),s]);
 for(const [m,b] of lines)for(const [n,c] of lines){if(m.cmp(n)){let z=div(c.sub(b),m.sub(n));if(inrange(z,p0,p1))bpSet.push(z)}}
 const aP=[],bP=[],aG=[],bG=[];
 for(const p of bpSet){
   const t0=max(div(p,du),div(one.sub(p),eu)),t1=min(div(p,dl),div(one.sub(p),el));
   if(t0.cmp(t1)>0)throw Error('Invalid reciprocal interval');
   const yl=min(mul(al,t0),mul(al,t1)),yu=max(mul(au,t0),mul(au,t1)),v=lines.map(([m,b])=>mul(m,p).add(b)),L=min(...v),U=max(...v);
   aP.push(yl.sub(U));bP.push(yu.sub(L));aG.push(yu.sub(U));bG.push(yl.sub(L));
 }
 return [[min(...aP),max(...bP)],[max(...aG),min(...bG)]];
}
function evaluate(f){
 const V=f.vertices.map(turn),r=f.budget,delta=q(f.radius),cap=div(q(f.threshold_width_cap_pp),hundred);
 const models={frozen:{s:zero,w:zero,kept:0},point:E.solve(f.calibration.point.map(turn),r),guaranteed:E.solve(f.calibration.guaranteed.map(turn),r)};
 const results={version:f.version,budget:r,radius:delta.str(),calibration_end:f.source.calibration_end,n_calibration:f.calibration.guaranteed.length,models:Object.fromEntries(Object.entries(models).map(([k,z])=>[k,{shift:z.s.str(),dilation:z.w.str(),retained:z.kept}])),cases:[]};
 for(const c of f.cases){
   if(!(c.date>f.source.calibration_end))throw Error('Holdout must follow calibration');
   const [d1,a1,d2,a2]=turn(['dc1','ac1','dc2','ac2'].map(k=>c.sums[k])),p=div(d1,d1.add(d2)),y=div(a1.add(a2),d1.add(d2)),v=V.map(([u,s])=>mul(p,u).add(mul(one.sub(p),s))),L=min(...v),U=max(...v);
   const [P,G]=relativeBox(d1,a1,d2,a2,delta,V);
   for(const [got,expect] of [[p,c.p],[y,c.y],[L,c.L],[U,c.U],[P[0],c.P[0]],[P[1],c.P[1]],[G[0],c.G[0]],[G[1],c.G[1]]])if(got.cmp(q(expect)))throw Error('Fixture mismatch');
   const methods=Object.entries(models).map(([method,{s,w}])=>{const l=L.add(s).sub(w),u=U.add(s).add(w);return {method,lower:l.str(),upper:u.str(),covered:inrange(y,l,u),status:E.classify([P,G],s,w).toLowerCase(),width_pp:mul(hundred,u.sub(l)).str(),passes_width_cap:u.sub(l).cmp(cap)<=0}});
   results.cases.push({id:c.id,date:c.date,label:c.label,slots:c.slots,sums:c.sums,p:p.str(),y:y.str(),L:L.str(),U:U.str(),P:P.map(x=>x.str()),G:G.map(x=>x.str()),methods});
 }
 return results;
}
root.ERIRWorked={evaluate,q,relativeBox};
})(typeof window!=='undefined'?window:this);
