"use strict";
const $=id=>document.getElementById(id),l=CDL;
let token=null,expires=0,timer=null,rows=[],pending=[],page=0,busy=false,epoch=0;
function msg(key,error=false,detail=""){$("status").textContent=(l[key]||key)+(detail?" · "+detail:"");$("status").className="status "+(error?"error":"ok");}
function clear(){epoch++;token=null;expires=0;clearTimeout(timer);rows=[];pending=[];$("workspace").hidden=true;$("login").hidden=false;$("identity").textContent="";$("records").replaceChildren();$("preview").replaceChildren();$("file").value="";$("create-form").reset();$("import").disabled=true;$("password").value="";}
function authenticated(){if(!token||Date.now()>=expires){clear();throw Error("AUTH");}return token;}
function fail(e){if(e.message==="AUTH"){clear();msg("loggedout",true);}else msg(e.message==="DUPLICATE"?"duplicate":"error",true);}
function lock(value){busy=value;document.querySelectorAll("#workspace button,#workspace input,#workspace select,#login button").forEach(b=>b.disabled=value);if(!value){$("import").disabled=!pending.length;$("prev").disabled=page===0;$("next").disabled=rows.length<100;}}
async function action(fn){if(busy)return;lock(true);try{await fn();}catch(e){fail(e);}finally{lock(false);}}
$("login-form").addEventListener("submit",e=>{e.preventDefault();action(async()=>{
  const password=$("password").value;$("password").value="";
  const data=await CD.api("/auth/v1/token?grant_type=password",{method:"POST",body:{email:$("email").value.trim(),password}});
  if(!data.access_token)throw Error("AUTH");
  const allowed=await CD.api("/rest/v1/rpc/cd_is_admin",{method:"POST",token:data.access_token,body:{}});
  if(allowed!==true){msg("denied",true);return;}
  token=data.access_token;expires=Date.now()+Math.max(0,(data.expires_in||3600)-10)*1000;
  timer=setTimeout(()=>{clear();msg("loggedout",true);},Math.max(0,expires-Date.now()));
  $("login").hidden=true;$("workspace").hidden=false;$("identity").textContent=data.user?.email||"";$("status").textContent="";page=0;await refresh();
});});
$("logout").addEventListener("click",()=>action(async()=>{const old=token;clear();msg("loggedout");try{await CD.api("/auth/v1/logout?scope=local",{method:"POST",token:old});}catch{}}));
function button(key,fn,cls="secondary"){const b=document.createElement("button");b.type="button";b.textContent=l[key];b.className=cls;b.addEventListener("click",fn);return b;}
function render(){
  $("records").replaceChildren();
  for(const r of rows){const tr=document.createElement("tr");for(const s of [r.recipient,r.number,l[r.kind],r.issued_on]){const td=document.createElement("td");td.textContent=s;tr.append(td);}
    const td=document.createElement("td"),a=document.createElement("div");a.className="row";
    if(r.revoked)a.textContent=l.revoked;else{a.append(button("qr",()=>{try{authenticated();CD.qrDownload(r);}catch(e){fail(e);}}),button("pdf",()=>{try{authenticated();CDPDF.download(r,l);}catch(e){fail(e);}}),button("revoke",()=>{if(confirm(l.confirm))action(async()=>{await CD.api("/rest/v1/cd_certificates?code=eq."+r.code,{method:"PATCH",token:authenticated(),body:{revoked:true}});await refresh();});},"danger"));}
    td.append(a);tr.append(td);$("records").append(tr);}
  if(!rows.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.textContent=l.empty;tr.append(td);$("records").append(tr);}
  $("page").textContent=String(page+1);
}
async function refresh(){const n=epoch;const data=await CD.api("/rest/v1/cd_certificates?select=code,number,recipient,kind,issuer,purpose,achievement,issued_on,revoked&order=created_at.desc,code.asc&limit=100&offset="+page*100,{token:authenticated()});if(n!==epoch)return;rows=data;render();}
$("refresh").onclick=()=>action(refresh);$("prev").onclick=()=>action(async()=>{page=Math.max(0,page-1);await refresh();});$("next").onclick=()=>action(async()=>{page++;await refresh();});
function withNumber(row){return {...row,number:row.number||"CD-"+row.issued_on.slice(0,4)+"-"+crypto.randomUUID().replaceAll("-","").toUpperCase()};}
async function insert(values){
  // Require the permanent verification URL before issuing any real document.
  CD.verificationLink("00000000-0000-0000-0000-000000000000");
  const n=epoch;await CD.api("/rest/v1/cd_certificates",{method:"POST",token:authenticated(),body:values.map(withNumber),headers:{Prefer:"return=minimal"}});if(n!==epoch)return;
  msg("imported",false,String(values.length));page=0;await refresh();
}
$("create-form").addEventListener("submit",e=>{e.preventDefault();const fields=Object.fromEntries(new FormData(e.target));action(async()=>{const row=CD.normalize(fields);await insert([row]);e.target.reset();});});
$("template").onclick=()=>CD.download(new Blob(["\ufeffnumber,recipient,kind,issuer,purpose,achievement,issued_on\n"],{type:"text/csv;charset=utf-8"}),"certificate-template.csv");
$("file").addEventListener("change",()=>action(async()=>{
  pending=[];$("preview").replaceChildren();const f=$("file").files[0];if(!f)return;
  try{const n=epoch;const data=await CDImport.readFile(f);if(n!==epoch)return;pending=data;}catch(e){msg("error",true,e.message);return;}
  const p=document.createElement("p");p.textContent=l.rows+": "+pending.length;$("preview").append(p);
  const dl=document.createElement("dl");for(const row of pending){const d=document.createElement("div"),dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=(row.number||l.optional)+" · "+row.issued_on;dd.textContent=row.recipient+" · "+l[row.kind]+" · "+row.issuer+" · "+row.purpose+" · "+row.achievement;d.append(dt,dd);dl.append(d);}$("preview").append(dl);
}));
$("import").onclick=()=>action(async()=>{if(!pending.length)return;await insert(pending);pending=[];$("preview").replaceChildren();$("file").value="";});
if(!CD.configured()){$("login-button").disabled=true;msg("config",true);}
