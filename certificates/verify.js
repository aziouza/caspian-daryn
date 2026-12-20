"use strict";
const $=id=>document.getElementById(id),l=CDL;
const status=(key,error=false)=>{$("status").textContent=l[key];$("status").className="status"+(error?" error":"");};
async function verify(){
  $("result").hidden=true;
  if(!CD.configured()){status("config",true);return;}
  const code=$("code").value.trim();if(!CD.uuid.test(code)){status("invalid",true);return;}
  $("check").disabled=true;status("busy");
  try{
    const r=await CD.api("/rest/v1/rpc/cd_verify",{method:"POST",body:{p_code:code}});
    if(!["valid","revoked","not_found"].includes(r?.status))throw Error("API");
    $("status").textContent="";$("result").hidden=false;$("result").classList.toggle("bad",r.status!=="valid");
    $("result-title").textContent=l[r.status];$("details").replaceChildren();$("compare").hidden=r.status!=="valid";
    if(r.status==="valid")for(const k of ["recipient","kind","number","issuer","purpose","achievement","issued_on"]){
      if(!r[k])continue;const group=document.createElement("div"),dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=l[k];dd.textContent=k==="kind"?l[r[k]]:r[k];group.append(dt,dd);$("details").append(group);
    }
  }catch{status("error",true);}finally{$("check").disabled=false;}
}
$("verify-form").addEventListener("submit",e=>{e.preventDefault();verify();});
const p=new URLSearchParams(location.hash.slice(1));const c=p.get("code")||new URLSearchParams(location.search).get("code");
if(c){$("code").value=c;verify();}else if(!CD.configured()){status("config",true);$("check").disabled=true;}
