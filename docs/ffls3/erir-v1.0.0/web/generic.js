/* ERIR domain-independent audit wrapper; browser and Node; CC0 original code. */
(function(root){
const E=typeof module!=='undefined'&&module.exports?require('./erir_web.js'):root.ERIR;
const HEADER="id,base_lower,base_upper,measurement_lower,measurement_upper";
function csv(text){
 const lines=text.trim().replace(/^\uFEFF/,'').split(/\r?\n/);
 if(lines.shift()!==HEADER)throw Error('Required CSV header: '+HEADER);
 if(lines.length<1||lines.length>1000)throw Error('Provide 1–1000 rows per split');
 return lines.map((line,i)=>{
  const [id,...a]=line.split(',').map(v=>v.trim());
  if(!/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}$/.test(id)||a.length!==4||a.some(v=>v.length>160))throw Error('Invalid observation ID or row '+(i+2));
  const v=a.map(E.Q.of),res=E.residual(...v);
  return {id,v,res};
 });
}
function audit(cal,test,r,mode){
 if(!Number.isInteger(r)||r<0||r>=cal.length)throw Error('Require integer 0 ≤ budget < calibration size');
 if(!test.length||!cal.length)throw Error('Both sets must be nonempty');
 if(!['guaranteed','possible'].includes(mode))throw Error('Invalid mode');
 const ids=[...cal,...test].map(o=>o.id);if(new Set(ids).size!==ids.length)throw Error('Duplicate or overlapping IDs between splits');
 const j=mode==='guaranteed'?1:0,z=E.solve(cal.map(o=>o.res[j]),r);
 const counts={calibration:{guaranteed:0,ambiguous:0,impossible:0},holdout:{guaranteed:0,ambiguous:0,impossible:0}};
 const rows=[];
 for(const [split,data] of [['calibration',cal],['holdout',test]])for(const o of data){
  const status=E.classify(o.res,z.s,z.w).toLowerCase();counts[split][status]++;
  rows.push({id:o.id,split,repaired_lower:o.v[0].add(z.s).sub(z.w).str(),repaired_upper:o.v[1].add(z.s).add(z.w).str(),status});
 }
 return {mode,budget:r,calibration_n:cal.length,holdout_n:test.length,shift:z.s.str(),dilation:z.w.str(),retained:z.kept,counts,rows};
}
const api={csv,audit};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.ERIRGeneric=api;
})(typeof window!=='undefined'?window:this);
