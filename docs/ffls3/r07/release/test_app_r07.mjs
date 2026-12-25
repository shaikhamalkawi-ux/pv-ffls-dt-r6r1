import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const html=fs.readFileSync('R07/app.html','utf8'),script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
class El{constructor(value=''){this.value=value;this.options=[];this.innerHTML='';this.textContent='';this.disabled=false}add(o){this.options.push(o);if(!this.value)this.value=o.value}replaceChildren(){this.options=[];this.value=''}}
const fields={source:new El(),budget:new El('28'),schedule:new El('fixed'),site:new El(),scope:new El(),rows:new El(),cert:new El(),gate:new El(),influence:new El(),ain:new El('1.2'),bin:new El('-0.8'),custom:new El(),calc:new El()};fields.schedule.options=[{value:'fixed'},{value:'rolling'}];
vm.runInContext(script,vm.createContext({document:{getElementById:id=>fields[id]},Option:class{constructor(t,v){this.text=t;this.value=v}}}));
const rows=()=>fields.rows.innerHTML;
assert.equal((rows().match(/<tr>/g)||[]).length,6);
assert(rows().includes('114 / 125'));assert(rows().includes('10 / 125'));
fields.schedule.value='rolling';fields.schedule.onchange();assert(rows().includes('125 / 125'));assert.equal((rows().match(/<tr>/g)||[]).length,4);
fields.source.value='California – corrected PVDB';fields.source.onchange();assert(rows().includes('455 / 480'));assert(rows().includes('442 / 480'));
fields.source.value='North Macedonia – derived DC';fields.source.onchange();assert(rows().includes('529 / 557'));assert(rows().includes('533 / 557'));
fields.schedule.value='fixed';fields.schedule.onchange();assert(rows().includes('556 / 557'));assert(fields.influence.textContent.includes('Single-deletion'));
fields.source.value='North Macedonia – capacity guard';fields.source.onchange();assert(rows().includes('553 / 557'));
fields.calc.onclick();assert(fields.custom.innerHTML.includes('1.000 pp'));
fields.ain.value='0';fields.bin.value='2';fields.calc.onclick();assert(fields.custom.innerHTML.includes('Unchanged'));
fields.source.value='Brazil - held sites';fields.source.onchange();assert(rows().includes('432 / 585'));
console.log('R07 default, 4 new sources, fixed/rolling, split loss, influence, exact calculator, guarded sensitivity and archived data: PASS.');
