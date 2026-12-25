/* Exact saved endpoints from Python, decisions re-evaluated without changing the fit. */
function r03Classify(lo, hi, threshold) {
 if (!Number.isFinite(lo) || !Number.isFinite(hi)) return 'ABSTAIN';
 return lo > threshold ? 'ABOVE' : hi < threshold ? 'BELOW' : 'UNRESOLVED';
}
function r03Wrong(dec, observed, threshold) {
 return (dec === 'ABOVE' && !(observed > threshold)) || (dec === 'BELOW' && !(observed < threshold));
}
if (typeof module!=='undefined') module.exports={r03Classify,r03Wrong};
if (typeof document!=='undefined') {
 const $=id=>document.getElementById(id);
 fetch('r03_app_data.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(data=>{
 const pair=$('r03pair'),day=$('r03day'),theta=$('r03threshold'),method=$('r03method'),poly=$('r03poly');
 let selection;
 for(const k of Object.keys(data))pair.add(new Option(k,k));
 const fmt=n=>n===null?'—':Number(n).toFixed(6);
 function polygon(){
   const cvs=$('r03canvas'),ctx=cvs.getContext('2d'),W=cvs.width,H=cvs.height;
   ctx.clearRect(0,0,W,H);ctx.fillStyle='#f5faf9';ctx.fillRect(0,0,W,H);
   const plist=selection.polygons[poly.value]||[];const flat=plist.flat();
   if(!flat.length){ctx.fillStyle='#16334a';ctx.fillText('Empty set',20,20);return}
   const vs=flat.flat();const low=Math.max(0,Math.min(...vs)-.03),high=Math.min(1,Math.max(...vs)+.03),r=Math.max(high-low,.04);
   const x=v=>42+(v-low)/r*(W-65),y=v=>H-37-(v-low)/r*(H-65);
   ctx.strokeStyle='#a7bdb8';ctx.lineWidth=1;ctx.strokeRect(42,28,W-65,H-65);
   ctx.fillStyle='#16334a';ctx.font='14px system-ui';ctx.fillText('u (factor 1)',W-108,H-8);ctx.fillText('s (factor 2)',5,16);ctx.fillText(low.toFixed(2),42,H-20);ctx.fillText(high.toFixed(2),W-50,H-20);
   for(let i=0;i<plist.length;i++){
     const pts=plist[i];if(!pts.length)continue;ctx.beginPath();pts.forEach(([a,b],j)=>j?ctx.lineTo(x(a),y(b)):ctx.moveTo(x(a),y(b)));ctx.closePath();
     ctx.fillStyle=i?'rgba(207,124,49,.3)':'rgba(0,120,108,.3)';ctx.strokeStyle=i?'#b66b2c':'#00796d';ctx.fill();ctx.stroke();
     for(const [a,b] of pts){ctx.beginPath();ctx.arc(x(a),y(b),3,0,Math.PI*2);ctx.fillStyle=ctx.strokeStyle;ctx.fill()}
   }
 }
 function show(){
   const d=selection.days[day.selectedIndex],v=d.methods[method.value],t=Number(theta.value);
   const dec=r03Classify(v.lo,v.hi,t),bad=r03Wrong(dec,d.observed,t);
   $('r03result').textContent='Observed '+fmt(d.observed)+' | bound '+fmt(v.lo)+' to '+fmt(v.hi)+' | '+dec+(bad?' — wrong issued decision':'')+' | '+d.minutes+' common operating minutes.';
   $('r03status').textContent='At frozen 0.90 threshold: '+v.decision+'; '+v.reason+'; observed '+(v.covered?'inside':'outside')+' bound.';
   const q=selection.summary[method.value];
   $('r03counts').textContent='Full 2016 test at 0.90: '+q.eligible+' eligible · '+q.issued+' issued · '+q.wrong+' wrong · '+q.covered+' covered.';
   polygon();
 }
 function change(){
   selection=data[pair.value];day.replaceChildren();poly.replaceChildren();
   for(const d of selection.days)day.add(new Option(d.day+(Object.values(d.methods).some(v=>v.wrong)?' — failure example':'')));
   for(const k of Object.keys(selection.polygons))poly.add(new Option(k,k));show();
 }
 pair.onchange=change;day.onchange=method.onchange=theta.oninput=poly.onchange=show;change();
 }).catch(e=>{$('r03result').textContent='R03 data unavailable: '+e.message});
}
