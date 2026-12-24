/* Common compatible-set calculator: original code, CC0. Input rows are derived public NIST data. */
function constraintsN(rows,r,h,sgn){let a=[[-1,0,0],[0,-1,0],[1,0,1],[0,1,1],[-sgn,sgn,0]];for(let [p,b] of rows){let l=Math.max(0,p-r),v=Math.min(1,p+r),[lo,hi]=sgn===1?[l,v]:[v,l];a.push([lo,1-lo,b+h],[-hi,hi-1,-(b-h)])}return a}
function cutN(poly,[a,b,c]){let out=[];if(!poly.length)return out;const f=([u,s])=>a*u+b*s-c;for(let i=0;i<poly.length;i++){let x=poly[i],y=poly[(i+1)%poly.length],X=f(x),Y=f(y);if(X<=0)out.push(x);if(X<0&&Y>0||Y<0&&X>0){let t=X/(X-Y);out.push(x.map((v,k)=>v+t*(y[k]-v)))}}return out}
function regionsN(rows,r,h){return [1,-1].map(s=>constraintsN(rows,r,h,s).reduce(cutN,[[0,0],[1,0],[1,1],[0,1]]))}
function limitsN(P,z){let v=P.flat().map(([u,s])=>z*u+(1-z)*s);return v.length?[Math.min(...v),Math.max(...v)]:null}
function resultN(rows,r,h,z){let P=regionsN(rows,r,h),J=limitsN(P,z);if(!J)return null;let U=limitsN(P,1),S=limitsN(P,0);return {J,H:U.map((v,i)=>z*v+(1-z)*S[i]),U,S,P}}
if(typeof module!=='undefined')module.exports={resultN};
