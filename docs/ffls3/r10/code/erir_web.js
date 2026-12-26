/* ERIR exact decimal rational reference, original CC0 code. */
(function(root){
function gcd(a,b){a=a<0n?-a:a;b=b<0n?-b:b;while(b){const t=a%b;a=b;b=t;}return a||1n}
class Q{
 constructor(n,d=1n){if(!d)throw Error('Zero denominator');if(d<0n){n=-n;d=-d}let g=gcd(n,d);this.n=n/g;this.d=d/g}
 static of(x){if(x instanceof Q)return x;let s=String(x).trim();if(!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(s))throw Error('Finite decimal required');let [v,e='0']=s.toLowerCase().split('e');let sign=v.startsWith('-')?-1n:1n;v=v.replace(/^[+-]/,'');let [i,f='']=v.split('.');let pow=f.length-Number(e);if(!Number.isSafeInteger(pow)||Math.abs(pow)>100)throw Error('Decimal exponent too large');let n=BigInt((i||'0')+f)*sign;return pow>=0?new Q(n,10n**BigInt(pow)):new Q(n*10n**BigInt(-pow))}
 add(x){x=Q.of(x);return new Q(this.n*x.d+x.n*this.d,this.d*x.d)}
 sub(x){x=Q.of(x);return new Q(this.n*x.d-x.n*this.d,this.d*x.d)}
 half(){return new Q(this.n,this.d*2n)}
 abs(){return new Q(this.n<0n?-this.n:this.n,this.d)}
 cmp(x){x=Q.of(x);let k=this.n*x.d-x.n*this.d;return k<0n?-1:k>0n?1:0}
 str(){return this.d===1n?''+this.n:this.n+'/'+this.d}
 num(){return Number(this.n)/Number(this.d)}
}
let zero=Q.of(0), min=(a,b)=>a.cmp(b)<=0?a:b,max=(a,b)=>a.cmp(b)>=0?a:b;
function solve(I,r=0){I=I.map(x=>x.map(Q.of));let m=I.length-r;if(!Number.isInteger(r)||m<1||m>I.length)throw Error('Exception budget must satisfy 0 ≤ r < k');
 let ordered=I.slice().sort((x,y)=>x[0].cmp(y[0])||x[1].cmp(y[1])),h=[],best=null;
 function push(x){h.push(x);let j=h.length-1;while(j){let i=Math.floor((j-1)/2);if(h[i].cmp(h[j])<=0)break;[h[i],h[j]]=[h[j],h[i]];j=i}}
 function replace(x){h[0]=x;let i=0;while(2*i+1<h.length){let j=2*i+1;if(j+1<h.length&&h[j+1].cmp(h[j])<0)j++;if(h[i].cmp(h[j])<=0)break;[h[i],h[j]]=[h[j],h[i]];i=j}}
 for(let [A,B] of ordered){if(h.length<m)push(B);else if(B.cmp(h[0])>0)replace(B);if(h.length<m)continue;let w=max(zero,A.sub(h[0]).half()),s=min(max(zero,A.sub(w)),h[0].add(w));let key=[w,s.abs(),s];if(!best||key[0].cmp(best[0])<0||(key[0].cmp(best[0])===0&&(key[1].cmp(best[1])<0||(key[1].cmp(best[1])===0&&key[2].cmp(best[2])<0))))best=key}
 let w=best[0],s=best[2],kept=I.filter(([a,b])=>a.sub(w).cmp(s)<=0&&b.add(w).cmp(s)>=0).length;return {s,w,kept}}
function residual(L,U,yl,yu){[L,U,yl,yu]=[L,U,yl,yu].map(Q.of);if(L.cmp(U)>0||yl.cmp(yu)>0)throw Error('Lower endpoint exceeds upper endpoint');return [[yl.sub(U),yu.sub(L)],[yu.sub(U),yl.sub(L)]]}
function classify([P,G],s,w){function ok(x){return x[0].sub(w).cmp(s)<=0&&x[1].add(w).cmp(s)>=0}return ok(G)?'Guaranteed':ok(P)?'Ambiguous':'Impossible'}
const api={Q,solve,residual,classify};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.ERIR=api
})(typeof window!=='undefined'?window:this)
