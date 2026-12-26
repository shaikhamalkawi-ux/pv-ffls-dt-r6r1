from pathlib import Path
import pandas as pd,json
R=Path(__file__).resolve().parents[1]
d=pd.read_csv(R/'results/summary.csv')
records=d[['cohort','mode','method','n','coverage','width','score05','score10','score20','issued','wrong']].to_dict('records')
html=r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PV Twin Transport — R08</title>
<style>
:root{font-family:system-ui,sans-serif;color:#172a39;background:#eef3f6;line-height:1.45}*{box-sizing:border-box}
body{margin:0}header{background:#10384a;color:#fff;padding:2.15rem max(4vw,20px)}header p{max-width:780px;color:#d8e9ef;margin:0.5rem 0 0}h1{font-size:clamp(1.65rem,3vw,2.5rem);margin:0}h2{margin-top:0;font-size:1.3rem}main{max-width:1280px;margin:auto;padding:1.3rem}
section{background:#fff;border:1px solid #d9e3e9;padding:1.25rem;border-radius:12px;margin-bottom:1.2rem;box-shadow:0 3px 12px #164b5b0a}
.cols{display:grid;grid-template-columns:1.05fr 1fr;gap:1.25rem}.fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.8rem}
label{display:block;font-weight:650;font-size:.85rem;margin:.6rem 0 .25rem}textarea,input,select{font:inherit;border:1px solid #a9bdc8;background:#fbfdfe;border-radius:6px;width:100%;padding:.65rem;color:inherit}
textarea{min-height:160px;font-family:monospace}button{background:#0b6b73;color:white;border:0;border-radius:7px;font:inherit;font-weight:650;padding:.8rem 1rem;cursor:pointer;margin-top:1rem}
button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid #dc9c38}
.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.6rem}.metric{background:#edf4f6;padding:.9rem;border-radius:9px}.metric strong{font-size:1.30rem;display:block;color:#10384a;overflow-wrap:anywhere}
.small{font-size:.83rem;color:#526877}.notice{border-left:4px solid #c98c31;padding:.65rem .9rem;background:#fff8e9;margin:1rem 0}
.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:.9rem}th,td{padding:.55rem .5rem;border-bottom:1px solid #dae4e9;text-align:right;white-space:nowrap}th:first-child,td:first-child{text-align:left}th{background:#eef4f6;color:#284c5d}tbody tr:hover{background:#f4f9fa}.picked{background:#e4f2f1}.bad{color:#9e3e27}.ok{color:#126756}
canvas{width:100%;height:160px}footer{color:#526877;font-size:.82rem;margin:.6rem}.scroll{max-height:330px;overflow-y:auto}
@media(max-width:760px){.cols{grid-template-columns:1fr}.metrics{grid-template-columns:1fr 1fr}.fields{grid-template-columns:1fr 1fr}main{padding:.7rem}section{padding:.9rem}}
</style></head><body><header><h1>PV twin transport audit · R08</h1><p>Evaluate a prescribed commissioning exception budget, inspect the shift and dilation, and apply an explicit width-limited abstention rule. The benchmark explorer shows the archived paired replay; it does not select a model for you.</p></header>
<main><section><h2>Commissioning certificate</h2><div class="cols"><div><label for="samples">Commissioning rows: observed, lower, upper (ratio units)</label><textarea id="samples" spellcheck="false">0.95, 0.96, 0.98
0.96, 0.96, 0.99
0.97, 0.95, 0.98
0.96, 0.95, 0.98
0.94, 0.96, 0.99
-2.50, 0.95, 0.99</textarea>
<div class="fields"><div><label for="budget">Allowed commissioning exceptions</label><input id="budget" type="number" min="0" step="1" value="1"></div><div><label for="thresh">Decision threshold (ratio)</label><input id="thresh" type="number" step="any" value="0.94"></div><div><label for="ql">Query lower bound</label><input id="ql" type="number" step="any" value="0.95"></div><div><label for="qu">Query upper bound</label><input id="qu" type="number" step="any" value="0.98"></div><div><label for="cap">Maximum width (percentage points)</label><input id="cap" type="number" min="0" step="any" value="5"></div><div><label for="provenance">Metering provenance</label><select id="provenance"><option value="numeric">Numeric sensitivity only</option><option value="qualified">Service-specific metering verified by user</option></select></div></div><button id="calculate">Compute certificate</button><p id="error" role="alert" class="bad"></p></div>
<div><div class="metrics"><div class="metric">Offset (pp)<strong id="shift">—</strong></div><div class="metric">Dilation (pp)<strong id="dilation">—</strong></div><div class="metric">Retained<strong id="retained">—</strong></div></div><div class="notice" id="decision" aria-live="polite">Calculate to inspect the query.</div><p id="compare" class="small"></p><h3>Feasible repair path</h3><div class="table-wrap scroll"><table><thead><tr><th>Allowed exceptions</th><th>Offset (pp)</th><th>Dilation (pp)</th><th>Retained</th></tr></thead><tbody id="path"></tbody></table></div><p class="small">The browser uses floating-point arithmetic for interaction. The Python reference uses exact rational arithmetic on represented decimal endpoints. Exceptions do not delete source records.</p></div></div></section>
<section><h2>Matched test evidence</h2><div class="fields"><div><label for="cohort">Metering cohort</label><select id="cohort"><option value="brazil">Brazil — publisher preprocessed</option><option value="california">California — DC proxy</option><option value="direct">Nevada — separately recorded channels</option><option value="pvdb">PVDB — source-numeric sensitivity</option><option value="solarmagix">SolarMagix — derived DC</option><option value="solarmagix_guard">SolarMagix — guard sensitivity</option></select></div><div><label for="mode">Calibration schedule</label><select id="mode"><option value="fixed">Fixed (28 days)</option><option value="monthly">Monthly (previous 28 days)</option></select></div><div><label for="alpha">Interval score penalty</label><select id="alpha"><option value="score10">α = 0.10</option><option value="score05">α = 0.05</option><option value="score20">α = 0.20</option></select></div></div><div class="table-wrap"><table><thead><tr><th>Method</th><th>Pair-days</th><th>Containment (%)</th><th>Width (pp)</th><th>Score (pp)</th><th>Issued / wrong</th></tr></thead><tbody id="results"></tbody></table></div><p class="small">The five primary cohorts are not pooled. Guard results repeat SolarMagix dates. Class decisions are evaluated at the within-window commissioning median; they are not verified faults. A lower score is better but does not establish future calibration.</p></section>
<footer>Ghassan Malkawi — <a href="https://github.com/shaikhamalkawi-ux/pv-ffls-dt-r6r1/tree/main/docs/ffls3/r08">R08 code and aggregate evidence</a>. Research prototype; no maintenance or instrument-calibration guarantee.</footer></main>
<script id="core">
function solveRobust(rows,r){
 if(!Array.isArray(rows)||!Number.isInteger(r)||r<0||r>=rows.length||rows.length<1)throw Error("Invalid exception budget.");
 let I=rows.map(x=>{if(x.length!==3||x.some(v=>!Number.isFinite(v))||x[1]>x[2])throw Error("Every row must contain finite observed, lower, upper; lower ≤ upper.");return [x[0]-x[2],x[0]-x[1]];}).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
 let m=I.length-r,best=null;
 for(let j=m-1;j<I.length;j++){let A=I[j][0],B=I.slice(0,j+1).map(x=>x[1]).sort((a,b)=>b-a)[m-1];let w=Math.max(0,(A-B)/2),a=Math.min(Math.max(0,A-w),B+w);let key=[w,Math.abs(a),a];if(!best||key[0]<best.key[0]-1e-12||Math.abs(key[0]-best.key[0])<=1e-12&&(key[1]<best.key[1]-1e-12||Math.abs(key[1]-best.key[1])<=1e-12&&key[2]<best.key[2]))best={a,w,key};}
 best.retained=I.filter(x=>x[0]-best.w<=best.a+1e-12&&best.a<=x[1]+best.w+1e-12).length;
 return best;
}
function classify(l,u,threshold,cap,verified){if(!verified)return "WITHHOLD PHYSICAL CLAIM";if(u-l>cap+1e-12)return "ABSTAIN — width cap exceeded";return l>threshold?"ABOVE":u<threshold?"BELOW":"ABSTAIN — interval overlaps threshold";}
</script>
<script>
const benchmark=__DATA__;
const $=id=>document.getElementById(id);const fmt=v=>Number(v).toLocaleString("en-US",{maximumFractionDigits:4});
function parseRows(){return $("samples").value.trim().split(/\n+/).map(s=>s.trim().split(/[\s,;]+/).map(Number))}
function calculate(){try{const rows=parseRows(),r=Number($("budget").value),z=solveRobust(rows,r),f=solveRobust(rows,0);const lo=Number($("ql").value),hi=Number($("qu").value),t=Number($("thresh").value),cap=Number($("cap").value)/100;if([lo,hi,t,cap].some(v=>!Number.isFinite(v))||lo>hi||cap<0)throw Error("Invalid query or policy.");$("error").textContent="";$("shift").textContent=fmt(100*z.a);$("dilation").textContent=fmt(100*z.w);$("retained").textContent=z.retained+"/"+rows.length;const l=lo+z.a-z.w,u=hi+z.a+z.w;$("decision").textContent=classify(l,u,t,cap,$("provenance").value==="qualified")+" | corrected query ["+fmt(l)+", "+fmt(u)+"]";$("compare").textContent="Full repair dilation "+fmt(100*f.w)+" pp; selected dilation "+fmt(100*z.w)+" pp.";const body=$("path");body.replaceChildren();for(let k=0;k<rows.length;k++){const a=solveRobust(rows,k);const tr=document.createElement("tr");if(k===r)tr.className="picked";for(const v of [k,fmt(100*a.a),fmt(100*a.w),a.retained+"/"+rows.length]){const td=document.createElement("td");td.textContent=v;tr.append(td)}body.append(tr)} }catch(e){$("error").textContent=e.message}}
function showResults(){const tbody=$("results");tbody.replaceChildren();const alpha=$("alpha").value;for(const row of benchmark.filter(x=>x.cohort===$("cohort").value&&x.mode===$("mode").value)){const tr=document.createElement("tr");for(const v of [row.method.replaceAll("_"," "),row.n,fmt(100*row.coverage),fmt(100*row.width),fmt(100*row[alpha]),row.issued+" / "+row.wrong]){const td=document.createElement("td");td.textContent=v;tr.append(td)}tbody.append(tr)}}
$("calculate").addEventListener("click",calculate);for(const id of ["cohort","mode","alpha"])$(id).addEventListener("change",showResults);calculate();showResults();
</script></body></html>"""
(R/'public/r08.html').write_text(html.replace('__DATA__',json.dumps(records,separators=(',',':'))))
