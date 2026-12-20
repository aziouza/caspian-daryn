
const $=id=>document.getElementById(id);const keys=[
  "events",
  "news",
  "documents",
  "results",
  "about",
  "contests",
  "science",
  "arts",
  "projects",
  "winners",
  "protocols",
  "contact",
  "pupils",
  "tasks",
  "teachers",
  "methods",
  "schools",
  "ability"
];const labels={
  "events": "Күнтізбе",
  "news": "Жаңалықтар",
  "documents": "Құжаттар",
  "results": "Жария нәтижелер",
  "about": "Біз туралы",
  "contests": "Зияткерлік олимпиадалар",
  "science": "Ғылыми жобалар",
  "arts": "Шығармашылық байқаулар",
  "projects": "Жаңа жобалар",
  "winners": "Жеңімпаздар",
  "protocols": "Хаттамалар",
  "contact": "Байланыс",
  "pupils": "Оқушыларға",
  "tasks": "Тапсырмалар",
  "teachers": "Мұғалімдерге",
  "methods": "Әдістемелік қор",
  "schools": "Мамандандырылған мектептер",
  "ability": "Qabilet"
};const api='https://api.github.com/repos/aziouza/caspian-daryn/contents/';let data=Object.fromEntries(keys.map(k=>[k,[]])),original='',sha='',token='',active='events',editing=null,dirty=false,busy=false;
function status(msg,error=false){$('status').textContent=msg;$('status').className='status '+(error?'error':'ok')}function formMessage(msg,error=false){$('form-message').textContent=msg;$('form-message').className='status '+(error?'error':'ok')}function normalize(o){return Object.fromEntries(keys.map(k=>[k,Array.isArray(o?.[k])?o[k].filter(x=>x&&typeof x.id==='string'&&typeof x.title==='string'):[]]))}function encode(s){const bytes=new TextEncoder().encode(s);let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));return btoa(binary)}function decode(s){return new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s/g,'')),c=>c.charCodeAt(0)))}function setBusy(s){busy=s;controls()}function controls(){document.body.classList.toggle('unlocked',Boolean(sha&&token));$('publish').disabled=!token||!dirty||busy;$('upload').disabled=!token||busy;$('connect').disabled=busy||!!token;$('disconnect').disabled=!token||busy;$('connection').textContent=token?'Қосылған':'Қосылмаған';$('list-note').textContent=dirty?'Жарияланбаған өзгерістер бар.':'Жарияланған мазмұн.';$('list-note').className=dirty?'muted dirty':'muted'}function safeLink(s){if(!s)return true;try{if(/^documents\/[a-zA-Z0-9._-]+\.pdf$/.test(s))return true;return false}catch(e){return false}}
async function request(path,options={}){const headers={'Accept':'application/vnd.github+json','Authorization':'Bearer '+token,'Content-Type':'application/json'};const r=await fetch(api+path,{...options,headers});let body;try{body=await r.json()}catch(e){body={}}if(!r.ok)throw Error('GitHub: '+r.status+' '+(body.message||''));return body}
function render(){const stats=$('stats');stats.replaceChildren();for(const k of keys){const b=document.createElement('button');b.className='stat';b.setAttribute('aria-pressed',String(k===active));const s=document.createElement('span'),n=document.createElement('strong');s.textContent=labels[k];n.textContent=data[k].length;b.append(s,n);b.onclick=()=>{active=k;resetForm();render()};stats.append(b)}$('list-title').textContent=labels[active];const list=$('list');list.replaceChildren();if(!data[active].length){const e=document.createElement('div');e.className='empty';e.textContent='Әзірге жазба жоқ. Жаңа жазба қосыңыз.';list.append(e)}for(const item of data[active]){const row=document.createElement('article');row.className='list-item';const text=document.createElement('div'),h=document.createElement('h3'),p=document.createElement('p');h.textContent=item.title;p.textContent=[item.date,item.description,item.link].filter(Boolean).join('\n');p.className='muted';text.append(h,p);const actions=document.createElement('div');actions.className='actions';const edit=document.createElement('button');edit.textContent='Өңдеу';edit.onclick=()=>{editing={key:active,id:item.id};$('category').value=active;$('title').value=item.title;$('date').value=item.date||'';$('description').value=item.description||'';$('link').value=item.link||'';$('form-title').textContent='Жазбаны өңдеу';$('title').focus()};const del=document.createElement('button');del.className='danger';del.textContent='Жою';del.onclick=()=>{if(confirm('Осы жазбаны жобадан жою керек пе?')){data[active]=data[active].filter(x=>x.id!==item.id);dirty=true;resetForm();render()}};actions.append(edit,del);row.append(text,actions);list.append(row)}controls()}
function resetForm(){editing=null;$('entry').reset();$('category').value=active;$('form-title').textContent='Жаңа жазба';formMessage('')}
$('cancel').onclick=resetForm;
$('entry').onsubmit=e=>{e.preventDefault();const title=$('title').value.trim(),link=$('link').value.trim(),key=$('category').value;if(!title){formMessage('Тақырып енгізіңіз.',true);return}if(!safeLink(link)){formMessage('Жүктелген PDF жолын енгізіңіз.',true);return}const id=editing?.id||(crypto.randomUUID?.()||Date.now().toString(36));const item={id,title,date:$('date').value,description:$('description').value.trim(),link};if(editing)data[editing.key]=data[editing.key].filter(x=>x.id!==editing.id);data[key].push(item);active=key;dirty=true;resetForm();render();formMessage('Жоба сақталды. Жариялау батырмасын басыңыз.')};
$('connect').onclick=async()=>{if(!$('token').value.trim()){status('Токенді енгізіңіз.',true);return}token=$('token').value.trim();$('token').value='';setBusy(true);try{const owner=await fetch('https://api.github.com/user',{headers:{Authorization:'Bearer '+token},redirect:'error',cache:'no-store'});if(!owner.ok||(await owner.json()).id!==355065725)throw Error('Тек сайт иесіне рұқсат берілген.');const f=await request('data/content.json?ref=main');const next=normalize(JSON.parse(decode(f.content)));if(dirty&&JSON.stringify(next)!==original){if(!confirm('GitHub мазмұны өзгерген. Жергілікті жобаны алып тастап, жаңа деректерді жүктеу керек пе?'))throw Error('Жоба сақталды; қайта қосылғанда жаңартыңыз.');data=next;dirty=false}else if(!dirty)data=next;original=JSON.stringify(next);sha=f.sha;status('GitHub байланысы орнатылды.')}catch(e){token='';sha='';status(e.message,true)}finally{setBusy(false);render()}};
$('disconnect').onclick=()=>{token='';sha='';dirty=false;resetForm();status('GitHub байланысы жабылды.');controls()};
$('publish').onclick=async()=>{if(!token||!sha||!dirty)return;setBusy(true);try{const payload={message:'Update Caspian Daryn olympiad content',content:encode(JSON.stringify(data,null,2)+'\n'),sha,branch:'main'};const r=await request('data/content.json',{method:'PUT',body:JSON.stringify(payload)});sha=r.content.sha;original=JSON.stringify(data);dirty=false;status('Жарияланды! GitHub Pages жаңартуды аяқтаған соң сайтта көрінеді.')}catch(e){status('Жариялау сәтсіз: '+e.message+' Егер SHA қақтығысы болса, жобаны сақтап алып, қайта қосылыңыз.',true)}finally{setBusy(false);render()}};
$('upload').onclick=async()=>{const file=$('pdf').files[0];if(!token||!file){formMessage('Алдымен PDF таңдаңыз және GitHub-қа қосылыңыз.',true);return}if(file.size>8*1024*1024||!file.name.toLowerCase().endsWith('.pdf')){formMessage('Тек PDF, ең көбі 8 МБ.',true);return}if(!confirm('Бұл PDF жалпыға қолжетімді репозиторийге жүктеледі. Құжатты жариялауға рұқсат бар ма?'))return;setBusy(true);try{const bytes=new Uint8Array(await file.arrayBuffer());if(String.fromCharCode(...bytes.subarray(0,5))!=='%PDF-')throw Error('Файл шынайы PDF емес.');let text='';for(let i=0;i<bytes.length;i+=8192)text+=String.fromCharCode(...bytes.subarray(i,i+8192));const path='documents/'+Date.now()+'-'+(crypto.randomUUID?.().slice(0,8)||Math.random().toString(36).slice(2,10))+'.pdf';await request(path,{method:'PUT',body:JSON.stringify({message:'Upload public olympiad PDF',branch:'main',content:btoa(text)})});$('link').value=path;formMessage('PDF жүктелді. Енді жазбаны сақтап, жариялаңыз.')}catch(e){formMessage(e.message,true)}finally{setBusy(false)}};
fetch('../data/content.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(x=>{if(!dirty&&!token){data=normalize(x);original=JSON.stringify(data);render()}}).catch(()=>status('Жарияланған мазмұнды жүктеу мүмкін болмады. GitHub-қа қосылыңыз.',true));resetForm();render();
