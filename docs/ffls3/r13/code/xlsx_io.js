/* Minimal local OOXML .xlsx reader/writer (CC0). Values only, no formulas.
   ZIP supports stored and raw DEFLATE entries; CRC and size checked. No network. */
(function(root){
'use strict';
const enc=new TextEncoder(),dec=new TextDecoder('utf-8',{fatal:true});
const xmlEscape=x=>String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const crcTab=Array.from({length:256},(_,i)=>{for(let j=0;j<8;j++)i=(i>>>1)^((i&1)?0xedb88320:0);return i>>>0});
function crc(b){let c=0xffffffff;for(const v of b)c=(c>>>8)^crcTab[(c^v)&255];return (c^0xffffffff)>>>0}
const join=xs=>{const out=new Uint8Array(xs.reduce((a,x)=>a+x.length,0));let p=0;for(const x of xs){out.set(x,p);p+=x.length}return out;};
function zip(files){let offset=0;const locals=[],central=[];for(const [name,txt] of Object.entries(files)){const n=enc.encode(name),b=enc.encode(txt),l=new Uint8Array(30),c=new Uint8Array(46),L=new DataView(l.buffer),C=new DataView(c.buffer),chk=crc(b);
 L.setUint32(0,0x04034b50,true);L.setUint16(4,20,true);L.setUint32(14,chk,true);L.setUint32(18,b.length,true);L.setUint32(22,b.length,true);L.setUint16(26,n.length,true);
 C.setUint32(0,0x02014b50,true);C.setUint16(4,20,true);C.setUint16(6,20,true);C.setUint32(16,chk,true);C.setUint32(20,b.length,true);C.setUint32(24,b.length,true);C.setUint16(28,n.length,true);C.setUint32(42,offset,true);
 locals.push(l,n,b);central.push(c,n);offset+=l.length+n.length+b.length}
 const ctr=join(central),e=new Uint8Array(22),E=new DataView(e.buffer);E.setUint32(0,0x06054b50,true);E.setUint16(8,Object.keys(files).length,true);E.setUint16(10,Object.keys(files).length,true);E.setUint32(12,ctr.length,true);E.setUint32(16,offset,true);return join([...locals,ctr,e]);
}
async function unzip(input){const b=new Uint8Array(input),d=new DataView(b.buffer,b.byteOffset,b.byteLength),u=(i)=>d.getUint16(i,true),v=i=>d.getUint32(i,true);if(b.length>5000000||b.length<22)throw Error('Invalid or oversized XLSX (5 MB limit)');
 let e=b.length-22;while(e>=Math.max(0,b.length-65557)&&(v(e)!==0x06054b50||e+22+u(e+20)!==b.length))e--;if(e<Math.max(0,b.length-65557))throw Error('Not an XLSX ZIP archive');
 if(u(e+4)||u(e+6)||u(e+8)!==u(e+10)||u(e+10)>200)throw Error('Unsupported multi-disk or large ZIP');
 let p=v(e+16),size=v(e+12),sum=0;const entries=new Map();if(p+size>e)throw Error('Invalid ZIP directory');
 for(let k=0;k<u(e+10);k++){if(p+46>e||v(p)!==0x02014b50)throw Error('Invalid ZIP entry');const flags=u(p+8),method=u(p+10),check=v(p+16),cs=v(p+20),us=v(p+24),nl=u(p+28),xl=u(p+30),cl=u(p+32),off=v(p+42),name=dec.decode(b.subarray(p+46,p+46+nl));p+=46+nl+xl+cl;
 if(flags&1||![0,8].includes(method)||us>4000000||(sum+=us)>12000000||off+30>b.length||v(off)!==0x04034b50||entries.has(name))throw Error('Unsupported or oversized ZIP entry');
 const start=off+30+u(off+26)+u(off+28);if(start+cs>b.length)throw Error('Truncated ZIP entry');entries.set(name,{method,check,cs,us,start})}
 return {names:[...entries.keys()],get:async name=>{const x=entries.get(name);if(!x)throw Error('Missing XLSX part '+name);let bytes=b.slice(x.start,x.start+x.cs);if(x.method===8){if(typeof DecompressionStream==='undefined')throw Error('Compressed XLSX requires a modern browser');const reader=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();const chunks=[];let n=0;while(true){const {value,done}=await reader.read();if(done)break;n+=value.length;if(n>x.us){await reader.cancel();throw Error('ZIP expansion exceeds declared size')}chunks.push(value)}bytes=join(chunks)}if(bytes.length!==x.us||crc(bytes)!==x.check)throw Error('ZIP checksum/size mismatch');return dec.decode(bytes)}}
}
const ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main',rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships',pkg='http://schemas.openxmlformats.org/package/2006/relationships';
function makeXlsx(rows){const sheet=rows.map((r,i)=>'<row r="'+(i+1)+'">'+r.map((x,j)=>'<c r="'+String.fromCharCode(65+j)+(i+1)+'" t="inlineStr"><is><t xml:space="preserve">'+xmlEscape(x)+'</t></is></c>').join('')+'</row>').join('');
 return zip({'[Content_Types].xml':'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
 '_rels/.rels':'<Relationships xmlns="'+pkg+'"><Relationship Id="rId1" Type="'+rel+'/officeDocument" Target="xl/workbook.xml"/></Relationships>',
 'xl/workbook.xml':'<workbook xmlns="'+ns+'" xmlns:r="'+rel+'"><sheets><sheet name="Inputs" sheetId="1" r:id="rId1"/></sheets></workbook>',
 'xl/_rels/workbook.xml.rels':'<Relationships xmlns="'+pkg+'"><Relationship Id="rId1" Type="'+rel+'/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
 'xl/worksheets/sheet1.xml':'<worksheet xmlns="'+ns+'"><sheetData>'+sheet+'</sheetData></worksheet>'})
}
async function parseXlsx(buf){const Z=await unzip(buf);if(Z.names.some(x=>/vbaProject\.bin$/i.test(x)))throw Error('Macro workbooks are not supported');
 const load=async p=>{const text=await Z.get(p);if(/<!DOCTYPE|<!ENTITY/i.test(text))throw Error('Unsupported XML declaration');const d=new DOMParser().parseFromString(text,'application/xml');if(d.getElementsByTagName('parsererror').length)throw Error('Invalid XML: '+p);return d};
 const all=(d,t)=>Array.from(d.getElementsByTagNameNS('*',t)),one=(d,t)=>all(d,t)[0],w=await load('xl/workbook.xml'),r=await load('xl/_rels/workbook.xml.rels');
 const sheets=all(w,'sheet').filter(x=>!['hidden','veryHidden'].includes(x.getAttribute('state'))),s=sheets.find(x=>x.getAttribute('name')==='Inputs')||sheets[0];if(!s)throw Error('No visible input worksheet');
 const rid=s.getAttributeNS(rel,'id')||s.getAttribute('r:id'),R=all(r,'Relationship').find(x=>x.getAttribute('Id')===rid);if(!R||R.getAttribute('TargetMode')==='External')throw Error('Invalid worksheet relationship');
 const target=R.getAttribute('Target'),path=target.startsWith('/')?target.slice(1):'xl/'+target;if(!/^xl\/worksheets\/[^/]+\.xml$/.test(path))throw Error('Unsupported worksheet path');
 let shared=[];if(Z.names.includes('xl/sharedStrings.xml'))shared=all(await load('xl/sharedStrings.xml'),'si').map(x=>all(x,'t').map(t=>t.textContent).join(''));
 const ws=await load(path),rows=[];for(const r of all(ws,'row')){const row=Array(6).fill('');let used=false,seen=new Set();for(const c of all(r,'c')){if(one(c,'f'))throw Error('Formula cells are unsupported. Paste values in Excel first.');
 const ref=c.getAttribute('r')||'',m=/^([A-Z]+)\d+$/.exec(ref),type=c.getAttribute('t')||'n';let val=one(c,'v')?.textContent??'';if(type==='inlineStr')val=all(c,'t').map(t=>t.textContent).join('');else if(type==='s'){if(!/^\d+$/.test(val)||+val>=shared.length)throw Error('Invalid shared string index');val=shared[+val]}else if(!['n','str'].includes(type)&&val)throw Error('Unsupported Excel cell type; use decimal values or text');
 if(!val.trim())continue;if(!m||m[1].length!==1||m[1]>'F')throw Error('Expected exactly six columns A–F');let j=m[1].charCodeAt(0)-65;if(seen.has(j))throw Error('Duplicate Excel cell');seen.add(j);row[j]=val;used=true;}
 if(used)rows.push(row);if(rows.length>1001)throw Error('Limit: 1000 data rows');}return rows
}
root.ERIRXlsx={makeXlsx,parseXlsx,unzip};
})(typeof window!=='undefined'?window:globalThis);
