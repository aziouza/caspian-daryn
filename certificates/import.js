(function(){
"use strict";
const decoder=new TextDecoder();
const max=10*1024*1024;
function xml(s){const doc=new DOMParser().parseFromString(s,"application/xml");if(doc.querySelector("parsererror"))throw Error("XML");return doc;}
function csv(s){
  s=s.replace(/^\uFEFF/,"");const sep=s.split(/\r?\n/)[0].includes(";")?";":",",rows=[];let row=[],field="",quoted=false;
  for(let i=0;i<s.length;i++){let c=s[i];if(quoted){if(c==='"'){if(s[i+1]==='"'){field+='"';i++;}else quoted=false;}else field+=c;}
  else if(c==='"'&&!field)quoted=true;else if(c===sep){row.push(field);field="";}else if(c==="\n"){row.push(field.replace(/\r$/,""));rows.push(row);row=[];field="";}else field+=c;}
  if(quoted)throw Error("CSV quotes");if(row.length||field)rows.push([...row,field]);return rows;
}
async function xlsx(buffer){
  const bytes=new Uint8Array(buffer),v=new DataView(buffer),files=new Map();let end=-1;
  for(let p=bytes.length-22;p>=Math.max(0,bytes.length-65557);p--)if(v.getUint32(p,true)===0x06054b50){end=p;break;}
  if(end<0)throw Error("ZIP");
  const count=v.getUint16(end+10,true);let pos=v.getUint32(end+16,true);if(count>1000)throw Error("ZIP count");
  for(let i=0;i<count;i++){
    if(v.getUint32(pos,true)!==0x02014b50)throw Error("ZIP directory");
    const size=v.getUint32(pos+24,true),packed=v.getUint32(pos+20,true),method=v.getUint16(pos+10,true),n=v.getUint16(pos+28,true),extra=v.getUint16(pos+30,true),comment=v.getUint16(pos+32,true),offset=v.getUint32(pos+42,true);
    const name=decoder.decode(bytes.subarray(pos+46,pos+46+n));files.set(name,{size,packed,method,offset});pos+=46+n+extra+comment;
  }
  async function read(name){
    const f=files.get(name);if(!f)return null;if(f.size>max||f.packed>max||v.getUint32(f.offset,true)!==0x04034b50)throw Error("ZIP size");
    const start=f.offset+30+v.getUint16(f.offset+26,true)+v.getUint16(f.offset+28,true);if(start+f.packed>bytes.length)throw Error("ZIP bounds");
    const b=bytes.subarray(start,start+f.packed);if(f.method===0)return decoder.decode(b);if(f.method!==8)throw Error("ZIP compression");
    const reader=new Blob([b]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader();let len=0,out="";
    const dec=new TextDecoder();while(true){const {done,value}=await reader.read();if(done)break;len+=value.length;if(len>max){await reader.cancel();throw Error("ZIP size");}out+=dec.decode(value,{stream:true});}
    return out+dec.decode();
  }
  const workbook=xml(await read("xl/workbook.xml"));
  if(workbook.querySelector('workbookPr[date1904="1"], workbookPr[date1904="true"]'))throw Error("1904 date system: export CSV with ISO dates");
  const sheet=workbook.getElementsByTagNameNS("*","sheet")[0],rid=sheet?.getAttributeNS("http://schemas.openxmlformats.org/officeDocument/2006/relationships","id");
  const rels=xml(await read("xl/_rels/workbook.xml.rels"));
  const rel=[...rels.getElementsByTagNameNS("*","Relationship")].find(r=>r.getAttribute("Id")===rid);
  if(!rel||rel.getAttribute("TargetMode")==="External")throw Error("Worksheet");
  const path=new URL(rel.getAttribute("Target"),"https://local.invalid/xl/workbook.xml").pathname.slice(1);
  if(!path.startsWith("xl/worksheets/"))throw Error("Worksheet path");
  const shared=await read("xl/sharedStrings.xml");
  const strings=shared?[...xml(shared).getElementsByTagNameNS("*","si")].map(si=>[...si.getElementsByTagNameNS("*","t")].map(t=>t.textContent).join("")):[];
  const doc=xml(await read(path)),rows=[];
  for(const row of doc.getElementsByTagNameNS("*","row")){
    const values=[];for(const cell of row.getElementsByTagNameNS("*","c")){
      const col=(cell.getAttribute("r")||"").match(/^[A-Z]+/)?.[0];if(!col)continue;
      let i=0;for(const c of col)i=i*26+c.charCodeAt(0)-64;if(i>64)continue;
      if(cell.getElementsByTagNameNS("*","f").length)throw Error("Formula cells are not accepted");
      const t=cell.getAttribute("t"),raw=cell.getElementsByTagNameNS("*","v")[0]?.textContent??"";
      values[i-1]=t==="s"?strings[Number(raw)]??"":t==="inlineStr"?[...cell.getElementsByTagNameNS("*","t")].map(x=>x.textContent).join(""):raw;
    }rows.push(values);if(rows.length>1001)throw Error("1000 rows maximum");
  }return rows;
}
async function readFile(file){
  if(file.size>max)throw Error("10 MB maximum");
  const rows=(/\.xlsx$/i.test(file.name)?await xlsx(await file.arrayBuffer()):/\.csv$/i.test(file.name)?csv(await file.text()):(()=>{throw Error("XLSX / CSV");})()).filter(row=>row.some(v=>String(v??"").trim()));
  if(rows.length<2||rows.length>1001)throw Error("1–1000 rows");
  const headers=rows.shift().map(x=>String(x??"").trim().toLowerCase());
  if(new Set(headers).size!==headers.length||!["recipient","kind","issuer","purpose","issued_on"].every(k=>headers.includes(k)))throw Error("Invalid headers");
  const seen=new Set();
  return rows.map((row,i)=>{
    try{
      const obj=Object.fromEntries(headers.map((k,j)=>[k,row[j]??""]));
      if(/^\d{5}$/.test(obj.issued_on)){const n=Number(obj.issued_on);obj.issued_on=new Date(Date.UTC(1899,11,30)+n*86400000).toISOString().slice(0,10);}
      const result=CD.normalize(obj);if(result.number&&seen.has(result.number))throw Error("Duplicate number");if(result.number)seen.add(result.number);return result;
    }catch(e){throw Error("Row "+(i+2)+": "+e.message);}
  });
}
window.CDImport={readFile};
})();

