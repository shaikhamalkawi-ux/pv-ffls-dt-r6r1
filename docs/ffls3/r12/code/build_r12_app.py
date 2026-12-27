"""Add R12 tutorial to the verified published R11 app, preserving all other functions."""
from pathlib import Path
import json,sys
P=Path(__file__).resolve().parent
base=Path(sys.argv[1]).read_text().replace('<p id="latestR12"><a href="r12.html">New: R12 two real plant worked examples</a></p>', '')
fixture=json.loads((P/'worked_examples_fixture.json').read_text())
section=r'''<section id="workedExamples"><h2>Start here: two real plant walkthroughs (R12)</h2><p>Choose an actual La Réunion measurement. Both cases reuse exactly the same fixed 28-day commissioning, ending 16 Nov 2021. The browser recomputes the fit and shared-denominator certificate; no mathematical background is required. The 0.5% channel radius and 3 pp width cap are illustrative, not meter specifications.</p><div class="controls"><div><label for="workedCase">Real example</label><select id="workedCase"><option value="first_test_day">First test day — 17 Nov 2021</option><option value="first_fully_shaded_window">First fully shaded half-hour — 8 Feb 2022, 11:30</option></select></div><button id="workedRun">Run example</button><button class="alt" id="workedExport">Export exact audit JSON</button></div><p id="workedError" class="error" role="alert"></p>
<h3>1. Read the two inverter channels</h3><p id="workedMeta" class="muted"></p><div class="scroll"><table><thead><tr><th>Inverter</th><th>DC power sum</th><th>AC power sum</th></tr></thead><tbody id="workedInputs"></tbody></table></div><p id="workedRatio"></p>
<h3>2. Calibrate without the test reading</h3><div class="metrics"><div class="metric">Offset<strong id="workedShift"></strong></div><div class="metric">Dilation per side<strong id="workedDilation"></strong></div><div class="metric">Calibration retained<strong id="workedRetained"></strong></div></div>
<h3>3. Compare the original and repaired model</h3><div class="scroll"><table><thead><tr><th>Method</th><th>Lower (%)</th><th>Upper (%)</th><th>Nominal inside?</th><th>Joint-box status</th><th>Width (pp)</th><th>3 pp cap</th></tr></thead><tbody id="workedRows"></tbody></table></div>
<h3>4. What should the engineer do?</h3><p id="workedDecision" class="note"></p><p class="muted">Power sums over matched samples are not integrated energy. Shading is a recorded experimental label, not an algorithm prediction. Public source: <a href="https://doi.org/10.5281/zenodo.7828879">Graillet et al., La Réunion dataset v3 (CC BY 4.0)</a>. <a href="https://github.com/shaikhamalkawi-ux/pv-ffls-dt-r6r1/tree/main/docs/ffls3/r12">Download Python example and provenance checks</a>.</p></section>'''
script=r'''
<script>
const WORKED_FIXTURE=__FIXTURE__, WX=ERIRWorked;
let workedResult;
function wrRow(vs){const tr=document.createElement('tr');for(const v of vs){const td=document.createElement('td');td.textContent=v;tr.append(td)}return tr}
function workedRun(){
 try{
  $('workedError').textContent='';workedResult=WX.evaluate(WORKED_FIXTURE);
  const c=workedResult.cases.find(x=>x.id===$('workedCase').value); if(!c)throw Error('Choose an example');
  const model=workedResult.models.guaranteed,perc=x=>(100*WX.q(x).num()).toFixed(3), pp=x=>WX.q(x).num().toFixed(3);
  $('workedMeta').textContent=c.date+' · '+c.slots+' matched samples · recorded label: '+c.label+'.';
  $('workedInputs').replaceChildren(wrRow(['1',c.sums.dc1,c.sums.ac1]),wrRow(['2',c.sums.dc2,c.sums.ac2]));
  $('workedRatio').textContent='DC share p = '+perc(c.p)+'%; observed AC/DC ratio = '+perc(c.y)+'%.';
  $('workedShift').textContent=(100*WX.q(model.shift).num()).toFixed(4)+' pp';
  $('workedDilation').textContent=(100*WX.q(model.dilation).num()).toFixed(4)+' pp';
  $('workedRetained').textContent=model.retained+' / '+workedResult.n_calibration;
  const names={frozen:'Frozen (original)',point:'Point repair (r=1)',guaranteed:'Guaranteed repair (r=1)'};
  $('workedRows').replaceChildren(...c.methods.map(m=>wrRow([names[m.method],perc(m.lower),perc(m.upper),m.covered?'Yes':'No',m.status,pp(m.width_pp),m.passes_width_cap?'Pass':'Exceeds'])));
  const g=c.methods.find(m=>m.method==='guaranteed');
  $('workedDecision').textContent=(c.id==='first_test_day'?'Case 1: the repaired interval contains the observed ratio; all states in the specified box are compatible. ':'Case 2: the fully shaded interval is nominally compatible, yet ambiguous under the stated box. Compatibility cannot identify power loss; consult independent power and irradiance. ')+(g.passes_width_cap?'The width cap is met; apply the threshold only if both ends lie on the same side.':'The repaired interval exceeds the illustrative 3 pp width cap: abstain from a threshold decision.');
  $('workedExport').disabled=false;
 }catch(e){workedResult=null;$('workedError').textContent=e.message;$('workedExport').disabled=true}
}
$('workedCase').addEventListener('change',workedRun);$('workedRun').addEventListener('click',workedRun);
$('workedExport').addEventListener('click',()=>{if(!workedResult)return;const b=new Blob([JSON.stringify({source:WORKED_FIXTURE.source,audit:workedResult},null,2)],{type:'application/json'}),u=URL.createObjectURL(b),a=document.createElement('a');a.href=u;a.download='ERIR_R12_worked_examples.json';a.click();URL.revokeObjectURL(u)});
workedRun();
</script>'''
assert base.count('</header>')==1 and base.count('</body>')==1
html=base.replace('</header>','</header>\n'+section,1).replace('</body>','<script>\n'+(P/'worked_examples_web.js').read_text()+'</script>\n'+script.replace('__FIXTURE__',json.dumps(fixture,ensure_ascii=False,separators=(',',':')))+'\n</body>',1)
html=html.replace('ERIR · exact interval certificate and independent photovoltaic validation','ERIR · exact interval certificate, independent photovoltaic validation, and two real worked examples (R12)',1)
out=P.parent/'public'; out.mkdir(exist_ok=True); (out/'r12.html').write_text(html)
