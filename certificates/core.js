(function(){
"use strict";
const config=window.CD_CONFIG;
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
function configured(){
  try{
    const u=new URL(config.url);
    if(u.protocol!=="https:"||!/^([a-z0-9-]+)\.supabase\.co$/.test(u.hostname)||u.pathname!=="/"||u.search||u.hash||u.username||u.password)return false;
    if(/^sb_publishable_[\w-]+$/.test(config.key))return true;
    const payload=JSON.parse(atob(config.key.split(".")[1].replace(/-/g,"+").replace(/_/g,"/")));
    return payload.role==="anon";
  }catch{return false;}
}
function verificationLink(code){
  if(!uuid.test(code))throw new Error("Invalid code");
  const url=new URL(config.verificationUrl);
  if(url.protocol!=="https:"||url.username||url.password||url.search||url.hash||!url.pathname.endsWith("/verify/"))throw new Error("Configure final verification URL");
  url.hash="code="+code;return url.href;
}
async function api(path, {method="GET",body,token,headers={}}={}){
  if(!configured())throw new Error("CONFIG");
  const h={apikey:config.key,"Content-Type":"application/json",...headers};
  if(token)h.Authorization="Bearer "+token;
  else if(!config.key.startsWith("sb_publishable_"))h.Authorization="Bearer "+config.key;
  const res=await fetch(config.url.replace(/\/$/,"")+path,{method,headers:h,body:body===undefined?undefined:JSON.stringify(body),cache:"no-store",referrerPolicy:"no-referrer",redirect:"error"});
  if(!res.ok){const e=new Error(res.status===401?"AUTH":res.status===409?"DUPLICATE":"API");e.status=res.status;throw e;}
  const text=await res.text();return text?JSON.parse(text):null;
}
const fields=["number","recipient","kind","issuer","purpose","achievement","issued_on"];
function normalize(row){
  const o=Object.fromEntries(fields.map(k=>[k,String(row[k]??"").trim()]));
  if(!o.number)delete o.number;
  if(o.number?.length>80)throw new Error("number");
  for(const [k,max] of [["recipient",160],["issuer",160],["purpose",300]])if(!o[k]||o[k].length>max)throw new Error(k);
  if(o.achievement.length>160||!["diploma","certificate"].includes(o.kind))throw new Error("achievement / kind");
  if(!/^\d{4}-\d{2}-\d{2}$/.test(o.issued_on)||!Number.isFinite(Date.parse(o.issued_on))||new Date(o.issued_on).toISOString().slice(0,10)!==o.issued_on)throw new Error("issued_on");
  return o;
}
function qrCanvas(code,scale=10){
  const qr=new QRCode(-1,QRErrorCorrectLevel.M);qr.addData(verificationLink(code));qr.make();
  const size=qr.getModuleCount(),canvas=document.createElement("canvas");canvas.width=canvas.height=(size+8)*scale;
  const ctx=canvas.getContext("2d");ctx.fillStyle="#fff";ctx.fillRect(0,0,canvas.width,canvas.height);ctx.fillStyle="#000";
  for(let r=0;r<size;r++)for(let c=0;c<size;c++)if(qr.isDark(r,c))ctx.fillRect((c+4)*scale,(r+4)*scale,scale,scale);
  return canvas;
}
function download(blob,name){
  const a=document.createElement("a"),url=URL.createObjectURL(blob);a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function safeName(x){return x.replace(/[^\p{L}\p{N}_.-]/gu,"_").slice(0,100)}
function qrDownload(row){qrCanvas(row.code).toBlob(b=>download(b,safeName(row.number)+".png"),"image/png")}
window.CD={configured,verificationLink,api,uuid,fields,normalize,qrCanvas,download,safeName,qrDownload};
})();

