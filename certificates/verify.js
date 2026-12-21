"use strict";
const $=id=>document.getElementById(id),l=CDL;
const status=(key,error=false)=>{$("status").textContent=l[key];$("status").className="status"+(error?" error":"");};
let revision=0;
function resetResult(){
  revision++;
  $("details").replaceChildren();
  $("result-title").textContent="";
  $("status").textContent="";
  $("check").disabled=!CD.configured();
  $("result").hidden=true;
}
function syncLinks(code){
  const url=new URL(location.href);
  url.searchParams.delete("code");
  url.hash=code ? "code="+encodeURIComponent(code) : "";
  if(url.href!==location.href)history.replaceState(null,"",url.href);
  document.querySelectorAll("[data-lang]").forEach(a=>{
    url.searchParams.set("lang",a.dataset.lang);
    a.href=url.href;
  });
}
async function verify(){
  resetResult();
  const current=revision;
  if(!CD.configured()){status("config",true);return;}
  const code=$("code").value.trim();if(!CD.uuid.test(code)){syncLinks("");status("invalid",true);return;}
  syncLinks(code);
  $("check").disabled=true;status("busy");
  try{
    const r=await CD.api("/rest/v1/rpc/cd_verify",{method:"POST",body:{p_code:code}});
    if(current!==revision)return;
    if(!["valid","revoked","not_found"].includes(r?.status))throw Error("API");
    $("status").textContent="";$("result").hidden=false;$("result").classList.toggle("bad",r.status!=="valid");
    $("result-title").textContent=l[r.status];$("details").replaceChildren();$("compare").hidden=r.status!=="valid";
    if(r.status==="valid")for(const k of ["recipient","kind","number","issuer","purpose","achievement","issued_on"]){
      if(!r[k])continue;const group=document.createElement("div"),dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=l[k];dd.textContent=k==="kind"?l[r[k]]:r[k];group.append(dt,dd);$("details").append(group);
    }
  }catch{if(current===revision)status("error",true);}finally{if(current===revision)$("check").disabled=false;}
}
$("verify-form").addEventListener("submit",e=>{e.preventDefault();verify();});
$("code").addEventListener("input",()=>{
  resetResult();
  syncLinks("");
  if(!CD.configured())status("config",true);
});
function loadCode(){
  resetResult();
  const code=new URLSearchParams(location.hash.slice(1)).get("code")||new URLSearchParams(location.search).get("code")||"";
  $("code").value=code;
  if(code)verify();
  else {
    syncLinks("");
    if(!CD.configured())status("config",true);
  }
}
window.addEventListener("hashchange",loadCode);
loadCode();

