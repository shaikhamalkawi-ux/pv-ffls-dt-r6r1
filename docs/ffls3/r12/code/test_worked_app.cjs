// Real Chromium test of the authored local R12 app; requires Playwright and Chromium.
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),assert=require('assert');
(async()=>{
 const exe=process.env.CHROMIUM_EXECUTABLE||'/usr/bin/chromium';
 const b=await chromium.launch({executablePath:exe,headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
 try{
  const p=await b.newPage({viewport:{width:1100,height:1100},acceptDownloads:true});let errs=[];p.on('pageerror',e=>errs.push(e.message));
  const file=process.argv[2]||path.join(__dirname,'../public/r12.html');
  await p.goto('file://'+path.resolve(file));
  const exp=JSON.parse(fs.readFileSync(path.join(__dirname,'worked_examples_expected.json'),'utf8'));
  const actual=await p.evaluate(()=>ERIRWorked.evaluate(WORKED_FIXTURE));
  assert.deepStrictEqual(actual,exp);
  assert.equal(await p.locator('#workedRetained').innerText(),'27 / 28');
  assert.match(await p.locator('#workedRows').innerText(),/95\.174\s+98\.389\s+Yes\s+guaranteed\s+3\.215\s+Exceeds/);
  assert.match(await p.locator('#workedDecision').innerText(),/abstain/);
  await p.locator('#workedCase').selectOption('first_fully_shaded_window');
  assert.match(await p.locator('#workedRows').innerText(),/95\.115\s+98\.596\s+Yes\s+ambiguous\s+3\.481\s+Exceeds/);
  assert.match(await p.locator('#workedDecision').innerText(),/cannot identify power loss/);
  const [dl]=await Promise.all([p.waitForEvent('download'),p.locator('#workedExport').click()]);
  assert.equal(dl.suggestedFilename(),'ERIR_R12_worked_examples.json');
  const exportData=JSON.parse(fs.readFileSync(await dl.path(),'utf8'));assert.deepStrictEqual(exportData.audit,exp);
  assert.equal(await p.locator('#workedError').innerText(),'');
  assert.equal(await p.locator('#kept').innerText(),'3 / 4');assert.equal(await p.locator('#evidence tr').count(),15);
  await p.locator('#reunMode').selectOption('fixed cross-scale');await p.locator('#reunLabel').selectOption('all shaded');assert.equal(await p.locator('#reunRows tr').count(),11);
  await p.locator('#genPreset').selectOption('water_flow');await p.locator('#genLoad').click();assert.match(await p.locator('#genStats').innerText(),/Configured repair \(r=1\)\s+1\/2\s+2\/5\s+5 \/ 6\s+3\s+1\s+1/);
  assert.deepStrictEqual(errs,[]);
  if(process.env.SCREENSHOT)await p.locator('#workedExamples').screenshot({path:process.env.SCREENSHOT});
  console.log('PASS: exact full Python/JS results for two cases, 3 methods each; tutorial switch, calibration, cap, export; old calculator, Portugal, Reunion, and synthetic toolkit. No browser page errors.');
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exit(1)});
