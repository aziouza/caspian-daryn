'use strict';
const $=id=>document.getElementById(id);
let csrf='',role='',page=0,cursors=[null],nextCursor=null,refreshId=0,query='',filterStatus='all';
const report=s=>{$('status').textContent=s};
async function api(path,opts={}){
 const headers=new Headers(opts.headers||{});
 if(opts.method==='POST' && csrf)headers.set('X-CSRF-Token',csrf);
 const r=await fetch('/api/'+path,{...opts,headers,credentials:'same-origin',cache:'no-store'});
 if(!r.ok){if(r.status===401 && path!=='login'){showLogin();}throw new Error('HTTP '+r.status);}
 return r.json();
}
function showLogin(){refreshId++;csrf='';role='';page=0;cursors=[null];nextCursor=null;query='';filterStatus='all';$('documentSearch').reset();$('workspace').hidden=true;$('logout').hidden=true;$('login').hidden=false;$('records').replaceChildren();$('auditRows').replaceChildren();}
async function enter(data){csrf=data.csrf;role=data.role;$('account').textContent=data.username+' · '+role;$('login').hidden=true;$('workspace').hidden=false;$('logout').hidden=false;$('audit').hidden=role!=='admin';await refresh();}
function cell(row,value){const t=document.createElement('td');t.textContent=value;row.append(t);return t;}
async function refresh(target=0){
 if(target===0)cursors=[null];
 const marker=++refreshId,cursor=cursors[target];
 const result=query||filterStatus!=='all'?await postJSON('certificates/search',{q:query,status:filterStatus,cursor:cursor||null,size:50}):await api('certificates/page?size=50'+(cursor?'&cursor='+encodeURIComponent(cursor):''));
 if(marker!==refreshId || !role)return;
 const body=$('records');body.replaceChildren();
 page=target;nextCursor=result.next_cursor;
 $('pageNumber').textContent=(page+1)+'-бет';
 $('previousPage').disabled=page===0;$('nextPage').disabled=!nextCursor;
 const rows=result.items;
 if(!rows.length){const tr=document.createElement('tr');const td=cell(tr,'Құжат табылмады.');td.colSpan=4;body.append(tr);}
 for(const d of rows){const tr=document.createElement('tr');cell(tr,d.number);cell(tr,d.recipient);cell(tr,d.revoked?'Жойылған':'Жарамды');const td=cell(tr,'');if(!d.revoked){for(const [type,label] of [['qr','QR PNG'],['pdf','PDF']]){const a=document.createElement('a');a.href='/api/certificates/'+encodeURIComponent(d.code)+'/'+type;a.textContent=label;td.append(a,' ');}if(role==='admin'){const b=document.createElement('button');b.type='button';b.textContent='Жою';b.className='secondary';b.onclick=async()=>{if(confirm('Құжаттың күшін жою керек пе?')){try{await api('certificates/'+encodeURIComponent(d.code)+'/revoke',{method:'POST'});await refresh(page);report('Құжат жойылды.');}catch(e){report(e.message);}}};td.append(b);}}body.append(tr);}
}
function formHandler(id,fn){$(id).addEventListener('submit',async e=>{e.preventDefault();const btn=e.target.querySelector('button');btn.disabled=true;try{await fn(e.target);}catch(err){report(err.message);}finally{btn.disabled=false;}});}
function postJSON(path,data){return api(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});}
formHandler('signin',async f=>{const data=await postJSON('login',Object.fromEntries(new FormData(f)));f.reset();await enter(data);report('');});
formHandler('issue',async f=>{const d=Object.fromEntries(new FormData(f));d.disclose_name=f.elements.disclose_name.checked;const r=await postJSON('certificates',d);f.reset();await refresh();report('Құжат жасалды: '+r.number);});
formHandler('import',async f=>{const r=await api('certificates/import',{method:'POST',body:new FormData(f)});f.reset();await refresh();report('Импортталды: '+r.created.length);});
$('logout').onclick=async()=>{try{await api('logout',{method:'POST'});showLogin();report('');}catch(e){report(e.message);}};
$('previousPage').onclick=()=>{if(page>0)refresh(page-1).catch(e=>report(e.message));};
$('nextPage').onclick=()=>{if(nextCursor){cursors[page+1]=nextCursor;refresh(page+1).catch(e=>report(e.message));}};
$('refresh').onclick=()=>refresh().catch(e=>report(e.message));
$('documentSearch').addEventListener('submit',e=>{
 e.preventDefault();query=$('documentQuery').value.trim();filterStatus=$('documentStatus').value;
 refresh().catch(err=>report(err.message));
});
$('resetSearch').onclick=()=>{$('documentSearch').reset();query='';filterStatus='all';refresh().catch(e=>report(e.message));};
$('auditRefresh').onclick=async()=>{try{const rows=await api('audit');$('auditRows').replaceChildren();for(const r of rows){const li=document.createElement('li');li.textContent=new Date(r.happened_at*1000).toLocaleString()+' · '+r.action+' · '+r.target;$('auditRows').append(li);}}catch(e){report(e.message);}};
$('template').onclick=()=>{const b=new Blob(['\ufeffnumber,recipient,kind,issuer,purpose,achievement,issued_on,disclose_name\n'],{type:'text/csv'});const u=URL.createObjectURL(b),a=document.createElement('a');a.href=u;a.download='certificate-template.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};
api('session').then(enter).catch(()=>showLogin());
