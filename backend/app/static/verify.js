'use strict';
const $=id=>document.getElementById(id);
const messages={
kk:['Құжатты тексеру','Тексеру коды','Тексеру','Жарамды','Жойылған','Табылмады','Тексеру мүмкін болмады',['Нөмір','Аты-жөні','Түрі','Мекеме','Іс-шара','Жетістік','Күні']],
ru:['Проверка документа','Код проверки','Проверить','Действителен','Аннулирован','Не найден','Ошибка проверки',['Номер','Имя','Тип','Организация','Мероприятие','Достижение','Дата']],
en:['Verify document','Verification code','Verify','Valid','Revoked','Not found','Verification unavailable',['Number','Recipient','Type','Issuer','Purpose','Achievement','Date']]
};
let version=0,current=null;
function render(){const l=messages[$('lang').value];document.documentElement.lang=$('lang').value;$('title').textContent=l[0];$('label').textContent=l[1];$('submit').textContent=l[2];$('results').replaceChildren();$('status').textContent='';if(!current)return;$('status').textContent=l[{valid:3,revoked:4,not_found:5,error:6}[current.status]||6];if(current.status==='valid')for(const [i,k] of ['number','recipient','kind','issuer','purpose','achievement','issued_on'].entries()){let dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=l[7][i];dd.textContent=current[k]??'';$('results').append(dt,dd);}}
async function check(){const v=++version;current=null;render();try{const r=await fetch('/api/verify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:$('code').value.trim()})});if(!r.ok)throw Error();const result=await r.json();if(v===version)current=result;}catch{if(v===version)current={status:'error'};}if(v===version)render();}
$('lang').onchange=render;$('code').oninput=()=>{version++;current=null;render();};$('verify').onsubmit=e=>{e.preventDefault();check();};const code=new URLSearchParams(location.hash.slice(1)).get('code');if(code){$('code').value=code;check();}
