const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert/strict');
const {execFileSync}=require('child_process');
const XML=require('xml-js'); // test-only DOM adapter; real browser uses native DOMParser
class XNode{constructor(x){this.x=x;this.children=(x.elements||[]).filter(y=>y.type==='element').map(y=>new XNode(y))}get textContent(){return (this.x.elements||[]).map(y=>['text','cdata'].includes(y.type)?(y.text??y.cdata):y.type==='element'?new XNode(y).textContent:'').join('')}getAttribute(k){return this.x.attributes?.[k]??null}getAttributeNS(ns,k){return this.getAttribute('r:'+k)}getElementsByTagNameNS(ns,k){return this.children.flatMap(v=>[...(v.x.name?.split(':').pop()===k?[v]:[]),...v.getElementsByTagNameNS(ns,k)])}getElementsByTagName(k){return this.getElementsByTagNameNS('*',k)}}
class DOMParser{parseFromString(s){return new XNode(XML.xml2js(s,{compact:false,trim:false}))}}
const P=__dirname, ctx={TextEncoder,TextDecoder,Blob,DecompressionStream,DOMParser};ctx.window=ctx;vm.createContext(ctx);
for(const f of ['erir_web.js','worked_examples_web.js','engineer.js','xlsx_io.js'])vm.runInContext(fs.readFileSync(path.join(P,f),'utf8'),ctx);
const E=ctx.ERIREngineer,X=ctx.ERIRXlsx,fixture=JSON.parse(fs.readFileSync(path.join(P,'worked_examples_fixture.json'),'utf8')),V=fixture.vertices;
let checks=0;function check(x,msg){assert.ok(x,msg);checks++};const json=x=>JSON.parse(JSON.stringify(x));
const pathCSV=path.join(P,'../examples/reunion_daily_29.csv'),csv=fs.readFileSync(pathCSV,'utf8'),rows=E.csvParse(csv),settings={mode:'pv',radius:'0.5',budget:'1',target:'G',threshold:'95',cap:'3'};
async function main(){
 const r=json(E.audit(rows.slice(1),settings,V)),expect=JSON.parse(fs.readFileSync(path.join(P,'../examples/reunion_expected.json'),'utf8'));assert.deepEqual(r,expect);checks++;
 const old=json(ctx.ERIRWorked.evaluate(fixture));assert.equal(r.fit.shift,old.models.guaranteed.shift);assert.equal(r.fit.dilation,old.models.guaranteed.dilation);assert.equal(r.fit.retained,27);assert.equal(r.tests[0].chosen.lower,old.cases[0].methods[2].lower);assert.equal(r.tests[0].chosen.upper,old.cases[0].methods[2].upper);checks+=5;
 check(r.tests[0].chosen.status==='Guaranteed'&&r.tests[0].chosen.decision==='Abstain','actual case decision');
 const copy=rows.slice(1).map(x=>x.slice());copy[28][3]='0';assert.deepEqual(json(E.audit(copy,settings,V)).fit,r.fit);checks++;
 for(const [change,settingsChange] of [[a=>a[0][2]='0',{}],[a=>a[0][0]=a[1][0],{}],[a=>a[0][1]='test',{}],[a=>a[0][2]='NaN',{}],[a=>a[0][2]='',{}],[a=>{}, {budget:'28'}],[a=>{}, {radius:'100'}],[a=>{}, {cap:''}],[a=>{}, {cap:'-1'}]]){const a=rows.slice(1).map(x=>x.slice());change(a);assert.throws(()=>E.audit(a,{...settings,...settingsChange},V));checks++}
 const g=[['C','cal','0','2','1','1'],['A','test','5','6','5','6'],['B','test','0','1','0','1'],['T','test','2','4','2','4']];const gr=json(E.audit(g,{mode:'generic',target:'G',budget:'0',threshold:'3',cap:'2',unit:'kPa'},V));assert.deepEqual(gr.tests.map(x=>x.chosen.decision),['Above','Below','Abstain']);checks++;
 const gs=json(E.audit(g,{mode:'generic',target:'P',budget:'0',threshold:'',cap:'',unit:'kPa'},V));check(gs.tests.every(x=>x.chosen.decision==='Not requested'),'optional threshold');
 assert.throws(()=>E.audit([['C','cal','2','1','0','1'],...g.slice(1)],{mode:'generic',target:'G',budget:'0',threshold:'3',cap:'2'},V));checks++;
 assert.deepEqual(json(E.csvParse('"id,1",cal,1,2,3,4\r\n"two""quote",test,1,2,3,4')), [['id,1','cal','1','2','3','4'],['two"quote','test','1','2','3','4']]);checks++;
 const generated=X.makeXlsx(rows);fs.writeFileSync(path.join(P,'../report/test_generated.xlsx'),generated);
 assert.deepEqual(json(await X.parseXlsx(generated)),json(rows));checks++;
 const independent=await X.parseXlsx(fs.readFileSync(path.join(P,'../report/test_independent.xlsx')));const ir=json(E.audit(E.normalize(independent,'pv'),settings,V));assert.deepEqual(ir.fit,r.fit);assert.deepEqual(ir.tests,r.tests);checks+=2;
 const numeric=await X.parseXlsx(fs.readFileSync(path.join(P,'../report/test_numeric.xlsx')));assert.deepEqual(json(E.audit(E.normalize(numeric,'generic'),{mode:'generic',target:'G',budget:'0',threshold:'3',cap:'2',unit:'kPa'},V)),gr);checks++;
 await assert.rejects(()=>X.parseXlsx(fs.readFileSync(path.join(P,'../report/test_formula.xlsx'))),/Formula/);checks++;
 await assert.rejects(()=>X.parseXlsx(new Uint8Array(30)));checks++;
 // Independently validate generated OOXML using openpyxl.
 const n=execFileSync('python',['-c','import openpyxl,sys; w=openpyxl.load_workbook(sys.argv[1]); print(w["Inputs"].max_row)',path.join(P,'../report/test_generated.xlsx')],{encoding:'utf8'}).trim();check(n==='30','openpyxl validates generated XLSX');
 console.log('PASS '+checks+' checks: full exact Python/JS audit, R12 replay, leakage isolation, validation, threshold rules, CSV, generated and independently compressed XLSX, rejected formulas and malformed XLSX. XML DOM adapter in Node; generated XLSX checked with openpyxl.');
}
main().catch(e=>{console.error(e);process.exit(1)});
