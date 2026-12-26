const path=require('path'),fs=require('fs'),assert=require('assert');
const p=path.join(__dirname,'..'),G=require('../web/generic.js');
const presets=JSON.parse(fs.readFileSync(path.join(p,'examples/presets.json'))),results=JSON.parse(fs.readFileSync(path.join(p,'evidence/fixture_results.json')));
for(const x of results){
 let q=presets.find(p=>p.id===x.example),res=G.audit(G.csv(q.calibration),G.csv(q.holdout),x.budget,x.mode);
 const {example,...y}=x;assert.deepStrictEqual(res,y);
}
const c=G.csv(presets[0].calibration),h=G.csv(presets[0].holdout);
assert.throws(()=>G.audit(c,c,0,'guaranteed'));assert.throws(()=>G.audit(c,h,-1,'guaranteed'));
assert.throws(()=>G.csv('id,base_lower,base_upper,measurement_lower,measurement_upper\na,2,1,0,1'));
console.log('PASS 18 Python/JS fixture parity cases: exact shift, dilation, repaired interval and status; invalid input rejected.');
