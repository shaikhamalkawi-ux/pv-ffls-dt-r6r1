const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
class El{constructor(v=''){this.value=v;this.textContent='';this.children=[];this.listeners={};this.disabled=false}append(...xs){this.children.push(...xs)}replaceChildren(...xs){this.children=xs}addEventListener(e,f){this.listeners[e]=f}click(){this.clicked=true}}
const ids={},html=fs.readFileSync(process.argv[2]||path.join(__dirname,'../public/r12.html'),'utf8');
for(const m of html.matchAll(/id="([^"]+)"/g))ids[m[1]]??=new El();
const defaults={rows:'0.90,0.94,0.92,0.93\n0.91,0.95,0.93,0.94\n0.90,0.92,0.95,0.96\n0.91,0.93,0.50,0.52',budget:'1',mode:'1',schedule:'fixed',region:'All regions',reunMode:'fixed',reunLabel:'All',genPreset:'manufacturing_pressure',genMode:'guaranteed',genBudget:'1',workedCase:'first_test_day'};
for(const [id,v] of Object.entries(defaults))ids[id].value=v;
let blob;const ctx={document:{getElementById:id=>ids[id],createElement:()=>new El()},URL:{createObjectURL:x=>{blob=x;return 'blob:test'},revokeObjectURL:()=>{}},Blob};ctx.window=ctx;vm.createContext(ctx);
for(const m of html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g))vm.runInContext(m[1],ctx);
const x=JSON.parse(vm.runInContext('JSON.stringify(ERIRWorked.evaluate(WORKED_FIXTURE))',ctx));
const exp=JSON.parse(fs.readFileSync(path.join(__dirname,'worked_examples_expected.json'),'utf8'));
assert.deepStrictEqual(x,exp);
function cell(id,row,col){return ids[id].children[row].children[col].textContent}
assert.equal(ids.workedRetained.textContent,'27 / 28');assert.equal(cell('workedRows',2,1),'95.174');assert.equal(cell('workedRows',2,4),'guaranteed');assert.equal(cell('workedRows',2,6),'Exceeds');assert.match(ids.workedDecision.textContent,/abstain/);
ids.workedCase.value='first_fully_shaded_window';ids.workedCase.listeners.change();assert.equal(cell('workedRows',2,1),'95.115');assert.equal(cell('workedRows',2,4),'ambiguous');assert.match(ids.workedDecision.textContent,/cannot identify power loss/);
ids.workedExport.listeners.click();assert(blob&&blob.type==='application/json');
assert(!ids.workedError.textContent);
assert.equal(ids.kept.textContent,'3 / 4');assert.equal(ids.evidence.children.length,15);
ids.reunMode.value='fixed cross-scale';ids.reunLabel.value='all shaded';ids.reunLabel.listeners.change();assert.equal(ids.reunRows.children.length,11);
ids.genPreset.value='water_flow';ids.genLoad.listeners.click();assert.equal(cell('genStats',1,1),'1/2');assert.equal(cell('genStats',1,2),'2/5');
(async()=>{console.log('PASS: exact Python/JS output (2 cases, 3 methods each); both tutorial controls, calibration, width cap, export; R11 base calculator, Portugal and Reunion table controls, and generic toolkit. DOM stub, not browser.')})()
