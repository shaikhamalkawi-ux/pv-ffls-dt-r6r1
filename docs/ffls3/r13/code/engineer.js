/* Original ERIR engineer workbench, CC0. Exact arithmetic via ERIR and ERIRWorked. */
(function(root){
'use strict';
const E=root.ERIR,W=root.ERIRWorked,Q=E.Q,q=W.q,z=q(0),o=q(1),h=q(100);
const mul=(a,b)=>new Q(a.n*b.n,a.d*b.d),div=(a,b)=>new Q(a.n*b.d,a.d*b.n);
const mn=xs=>xs.reduce((a,b)=>a.cmp(b)<=0?a:b),mx=xs=>xs.reduce((a,b)=>a.cmp(b)>=0?a:b);
const headers={pv:['id','split','dc1','ac1','dc2','ac2'],generic:['id','split','base_lower','base_upper','measurement_lower','measurement_upper']};
const number=(v,label)=>{v=String(v??'').trim();if(!v||v.length>48)throw Error(label+': finite decimal required (max 48 characters)');try{return Q.of(v)}catch(e){throw Error(label+': '+e.message)}};
function csvParse(s,delimiter=','){
 s=s.replace(/^\ufeff/,'');const rows=[];let row=[],field='',state=0;
 function cell(){row.push(field);field='';state=0}
 function line(){cell();if(row.some(x=>x.trim()))rows.push(row);row=[]}
 for(let i=0;i<s.length;i++){let c=s[i];if(state===1){if(c==='"'){if(s[i+1]==='"'){field+='"';i++}else state=2}else field+=c;continue}
 if(c===delimiter){cell();continue}if(c==='\n'||c==='\r'){if(c==='\r'&&s[i+1]==='\n')i++;line();continue}
 if(state===2)throw Error('Invalid CSV: text after closing quote');if(c==='"'){if(field)throw Error('Invalid CSV quote');state=1}else field+=c}
 if(state===1)throw Error('Unclosed CSV quote');if(field||row.length||state)line();return rows
}
const csvEncode=(rows,protect=false)=>rows.map(row=>row.map(v=>{v=String(v??'');if(protect&&/^[\s]*[=+@-]/.test(v)&&!/^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?$/.test(v))v="'"+v;return '"'+v.replace(/"/g,'""')+'"'}).join(',')).join('\r\n')+'\r\n';
function normalize(rows,mode){const H=headers[mode];if(!Array.isArray(rows)||rows.length<3||rows.length>1001)throw Error('Need header plus 2–1000 rows');
 const header=rows[0].map(x=>String(x).trim().toLowerCase());if(header.length!==H.length||H.some((x,i)=>x!==header[i]))throw Error('Expected columns: '+H.join(', '));
 return rows.slice(1).map((r,i)=>{if(r.length!==H.length)throw Error('Row '+(i+2)+': expected '+H.length+' columns');return r.map(x=>String(x??'').trim())})
}
function audit(raw,settings,vertices){
 const mode=settings.mode,H=headers[mode];if(!H)throw Error('Select an input mode');
 const rows=normalize([H,...raw],mode),unit=mode==='pv'?'percent / percentage points':String(settings.unit||'input units'),factor=mode==='pv'?h:o;
 const budget=String(settings.budget).trim();if(!/^\d+$/.test(budget))throw Error('Exception budget must be a nonnegative integer');const r=Number(budget);
 const target=settings.target;if(!['G','P'].includes(target))throw Error('Choose a fit type');
 const delta=mode==='pv'?div(number(settings.radius,'Radius (%)'),h):z;
 if(delta.cmp(z)<0||delta.cmp(o)>=0)throw Error('Radius must be in [0,100%)');
 const threshold=String(settings.threshold??'').trim()===''?null:div(number(settings.threshold,'Threshold'),factor);
 const cap=String(settings.cap??'').trim()===''?null:div(number(settings.cap,'Width cap'),factor);
 if(threshold!==null&&cap===null)throw Error('Threshold requires a width cap');
 if(cap!==null&&cap.cmp(z)<0)throw Error('Width cap must be nonnegative');
 const V=vertices.map(v=>v.map(q)),seen=new Set();let seenTest=false;
 const data=rows.map((a,i)=>{const label='Row '+(i+1),[id,split]=a;
 if(!id||id.length>100||seen.has(id))throw Error(label+': ID must be unique and nonempty (max 100 characters)');seen.add(id);
 if(!['cal','test'].includes(split))throw Error(label+': split must be cal or test');if(split==='test')seenTest=true;else if(seenTest)throw Error(label+': calibration must precede all test rows');
 const vals=a.slice(2).map((v,j)=>number(v,label+' '+H[j+2]));let L,U,y=null,PG;
 if(mode==='pv'){const [d1,a1,d2,a2]=vals;if(d1.cmp(z)<=0||d2.cmp(z)<=0)throw Error(label+': DC values must be positive');
  const p=div(d1,d1.add(d2)),v=V.map(([u,s])=>mul(p,u).add(mul(o.sub(p),s)));L=mn(v);U=mx(v);y=div(a1.add(a2),d1.add(d2));PG=W.relativeBox(d1,a1,d2,a2,delta,V);
 } else {L=vals[0];U=vals[1];PG=E.residual(...vals)}
 return {id,split,L,U,y,PG}
 });
 const cal=data.filter(x=>x.split==='cal'),test=data.filter(x=>x.split==='test');if(!cal.length||!test.length)throw Error('Need both calibration and test rows');if(!Number.isSafeInteger(r)||r>=cal.length)throw Error('Budget must be smaller than calibration count');
 const I=cal.map(x=>x.PG[target==='G'?1:0]),fit=E.solve(I,r),full=E.solve(I,0);
 const f=x=>x.str(),fs=x=>({shift:f(x.s),dilation:f(x.w),retained:x.kept});
 function check(x,model){const L=x.L.add(model.s).sub(model.w),U=x.U.add(model.s).add(model.w),width=U.sub(L),status=E.classify(x.PG,model.s,model.w);
 let decision='Not requested',reason='No threshold specified.';
 if(threshold!==null){if(width.cmp(cap)>0){decision='Abstain';reason='Repaired nominal envelope exceeds the width cap.'}
 else if(L.cmp(threshold)>0){decision='Above';reason='Both nominal envelope endpoints strictly exceed the threshold.'}
 else if(U.cmp(threshold)<0){decision='Below';reason='Both nominal envelope endpoints strictly fall below the threshold.'}
 else{decision='Abstain';reason='Nominal envelope touches or straddles the threshold.'}}
 return {lower:f(L),upper:f(U),width:f(width),status,decision,reason,nominal_inside:x.y===null?null:x.y.cmp(L)>=0&&x.y.cmp(U)<=0}
 }
 const tests=test.map(x=>({id:x.id,nominal:x.y===null?null:f(x.y),P:x.PG[0].map(f),G:x.PG[1].map(f),frozen:check(x,{s:z,w:z}),full:check(x,full),chosen:check(x,fit)}));
 return {version:'R13',mode,unit,target,budget:r,radius:f(delta),threshold:threshold===null?null:f(threshold),cap:cap===null?null:f(cap),calibration:cal.length,test_count:test.length,fit:fs(fit),full:fs(full),tests,headers:H,inputs:rows,vertices:mode==='pv'?vertices:null}
}
root.ERIREngineer={headers,csvParse,csvEncode,normalize,audit};
})(typeof window!=='undefined'?window:globalThis);
