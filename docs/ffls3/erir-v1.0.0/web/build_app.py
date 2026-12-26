"""Patch the frozen R11 HTML with a domain-independent workbench. No PV data changed."""
from pathlib import Path
import json
P=Path(__file__).resolve().parents[1]
base=(P/'web/r11_base.html').read_text()
presets=json.loads((P/'examples/presets.json').read_text())
head=r'''
<section id="generic-workbench"><h2>Cross-domain interval audit</h2>
<p>Fit a single exact offset and dilation using a calibration set only. Then assess a separate held-out set. Paste your own fixed-envelope CSV or choose an explicitly synthetic example. All numbers in each run must use the same units; the browser does not send them anywhere.</p>
<div class="controls"><div><label for="genPreset">Example</label><select id="genPreset"><option value="manufacturing_pressure">Manufacturing pressure (synthetic)</option><option value="water_flow">Water flow (synthetic)</option><option value="numerical_residual">Numerical residual (synthetic)</option></select></div><button id="genLoad" class="alt">Load example</button></div>
<p class="muted" id="genContext"></p>
<div class="grid"><div><label for="genCal">Calibration CSV</label><textarea id="genCal" spellcheck="false"></textarea></div><div><label for="genTest">Held-out CSV (distinct IDs)</label><textarea id="genTest" spellcheck="false"></textarea></div></div>
<div class="controls"><div><label for="genBudget">Allowed calibration exceptions</label><input type="number" min="0" step="1" value="1" id="genBudget" style="width:110px"></div><div><label for="genMode">Calibration requirement</label><select id="genMode"><option value="guaranteed">Guaranteed</option><option value="possible">Possible</option></select></div><button id="genRun">Run exact audit</button><button class="alt" id="genExport">Export audit JSON</button></div>
<p id="genError" role="alert" class="error"></p>
<div class="scroll"><table><thead><tr><th>Repair</th><th>Exact offset</th><th>Exact dilation</th><th>Calibration retained</th><th>Holdout guaranteed</th><th>Ambiguous</th><th>Impossible</th></tr></thead><tbody id="genStats"></tbody></table></div>
<div class="scroll" style="margin-top:14px"><table><thead><tr><th>Observation</th><th>Split</th><th>Repaired lower</th><th>Repaired upper</th><th>Status</th></tr></thead><tbody id="genRows"></tbody></table></div>
<p class="note">Guaranteed means the entire recorded measurement interval lies inside the repaired envelope; ambiguous means partial overlap; impossible means disjoint. These are compatibility statements, not probability, detection accuracy or independently certified measurement truth. Distinct IDs do not guarantee independence; supply a scientifically appropriate split. Select the budget before inspecting held-out outcomes.</p>
<p><a href="https://github.com/shaikhamalkawi-ux/pv-ffls-dt-r6r1/tree/main/docs/ffls3/erir-v1.0.0">ERIR Toolkit v1.0.0 — Python package, examples, verification and citation metadata</a>.</p></section>
'''
script=r'''<script>
const ERIR_PRESETS=__PRESETS__;let genericResult=null;
function genLoad(){const p=ERIR_PRESETS.find(x=>x.id===$('genPreset').value);$('genCal').value=p.calibration;$('genTest').value=p.holdout;$('genBudget').value=String(p.budget);$('genContext').textContent=p.note+' — units: '+p.unit+'. Synthetic example; not measured field data.';genRun();}
function genClear(){genericResult=null;$('genStats').replaceChildren();$('genRows').replaceChildren();$('genExport').disabled=true;}
function genRun(){genClear();try{const cal=ERIRGeneric.csv($('genCal').value),test=ERIRGeneric.csv($('genTest').value),r=Number($('genBudget').value),mode=$('genMode').value;if($('genBudget').value.trim()==='')throw Error('Enter a valid budget');
const a=ERIRGeneric.audit(cal,test,0,mode),b=ERIRGeneric.audit(cal,test,r,mode);genericResult={toolkit_version:'1.0.0',scope:'Compatibility only; holdout not used to fit',full:a,configured:b};
$('genStats').replaceChildren(...[['Full repair (r=0)',a],['Configured repair (r='+r+')',b]].map(([name,z])=>{const tr=document.createElement('tr');[name,z.shift,z.dilation,z.retained+' / '+z.calibration_n,z.counts.holdout.guaranteed,z.counts.holdout.ambiguous,z.counts.holdout.impossible].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td)});return tr}));
$('genRows').replaceChildren(...b.rows.map(z=>{const tr=document.createElement('tr');[z.id,z.split,z.repaired_lower,z.repaired_upper,z.status].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td)});return tr}));
$('genError').textContent='';$('genExport').disabled=false;}catch(e){$('genError').textContent=e.message;}}
$('genLoad').addEventListener('click',genLoad);$('genRun').addEventListener('click',genRun);
for(const id of ['genCal','genTest','genBudget','genMode'])$(id).addEventListener('input',()=>{genClear();$('genContext').textContent='Custom or edited input. All rows must share a common unit; enter a valid calibration/test split.';$('genError').textContent='Inputs changed; run the audit again.';});
$('genExport').addEventListener('click',()=>{if(!genericResult)return;let u=URL.createObjectURL(new Blob([JSON.stringify(genericResult,null,2)],{type:'application/json'})),a=document.createElement('a');a.href=u;a.download='ERIR_v1_audit.json';a.click();URL.revokeObjectURL(u)});genLoad();
</script>'''
# Add right after the generic single-set R10 section, preserving old contents.
needle='<section><h2>2. Independent Portugal evidence'
assert base.count(needle)==1
base=base.replace(needle,head+needle)
# The original solver and all old scripts execute before the appended generic wrapper.
assert base.count('</body>')==1
base=base.replace('</body>','<script>'+ (P/'web/generic.js').read_text() +'</script>'+script.replace('__PRESETS__',json.dumps(presets,separators=(',',':')) )+'</body>')
(P/'web/r11.html').write_text(base)
