const assert=require('assert'), {r03Classify,r03Wrong}=require('./r03_app.js');
const data=require('./r03_app_data.json');
let n=0,actual=0;
for (const x of Object.values(data)) for (const d of x.days) for (const v of Object.values(d.methods)){
 const act=r03Classify(v.lo,v.hi,.90);assert.equal(act,v.decision);assert.equal(r03Wrong(act,d.observed,.90),v.wrong);actual++;
}
assert.equal(r03Classify(.9,.95,.9),'UNRESOLVED');assert.equal(r03Classify(.85,.9,.9),'UNRESOLVED');assert.equal(r03Classify(null,null,.9),'ABSTAIN');assert.equal(r03Classify(.91,.95,.9),'ABOVE');assert.equal(r03Classify(.85,.89,.9),'BELOW');
console.log(JSON.stringify({real_day_method_checks:actual,boundary_tests:5,fit_pair_modes:Object.keys(data).length}));
