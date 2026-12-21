const search=document.querySelector('#search')
let category='0'
function filter(){
 let n=0
 for(const card of document.querySelectorAll('[data-category]')){
  card.hidden=(category!=='0' && category!==card.dataset.category)||!card.querySelector("h3").textContent.toLowerCase().includes(search.value.trim().toLowerCase())
  if(!card.hidden)n++
 }
 for(const track of document.querySelectorAll('[data-track]')){
  track.hidden=!track.querySelector('[data-category]:not([hidden])')
 }
 document.querySelector('#empty').hidden=n>0
}
search?.addEventListener('input',filter)
const buttons=document.querySelectorAll('[data-filter]')
buttons.forEach(b=>b.onclick=()=>{
 category=b.dataset.filter
 buttons.forEach(x=>x.setAttribute('aria-pressed',String(x===b)))
 filter()
})
document.querySelectorAll('[data-confirm]').forEach(b=>b.onclick=()=>confirm(b.dataset.confirm))
document.querySelector('#print')?.addEventListener('click',()=>window.print())
const menuButton=document.querySelector('#toggle')
const menu=document.querySelector('header nav')
function setMenu(open){
 menuButton.setAttribute('aria-expanded',String(open))
 menu.classList.toggle('open',open)
}
menuButton.addEventListener('click',()=>setMenu(!menu.classList.contains('open')))
menu.addEventListener('click',()=>setMenu(false))
document.addEventListener('keydown',e=>{if(e.key==='Escape')setMenu(false)})

const lang=['kk','ru','en'].indexOf(document.documentElement.lang)
const tr=s=>s.split('|').length===3?s.split('|')[lang].trim():s
const el=(tag,text='',cls='')=>{const n=document.createElement(tag); n.textContent=text; n.className=cls; return n}
let plans=[]
const feeds=document.querySelectorAll('[data-feed]')
async function loadContent(){
 const response=await fetch('data/content.json',{cache:'no-cache'})
 if(!response.ok)throw Error()
 const data=await response.json()
 plans=(data.events||[]).filter(e=>e.date).map(e=>({...e,endDate:e.endDate||e.date})).sort((a,b)=>a.date.localeCompare(b.date))
 for(const node of feeds){
  const key=node.dataset.feed
  const rows=(data[key]||[]).sort((a,b)=>(key==='events'?1:-1)*(a.date||'').localeCompare(b.date||''))
  if(!rows.length)node.append(el('p',tr('Әзірге жарияланым жоқ.|Публикаций пока нет.|No entries published yet.')))
  for(const item of rows){
   const card=el('article')
   if(item.date)card.append(el('small',item.date))
   card.append(el('h3',tr(item.title)),el('p',tr(item.description||item.venue||''),'copy'))
   if(/^documents\/[a-zA-Z0-9._-]+\.pdf$/.test(item.link)){
    const pdf=el('a','PDF','link');pdf.href=item.link;card.append(pdf)
   }
   if(/^https:\/\/daryn\.kz\/(?:kk\/)?[a-zA-Z0-9%-]+\/$/.test(item.link)||item.link==='https://qabyldau.daryn.kz/'){
    const source=el('a',new URL(item.link).hostname+' ↗','link')
    source.href=item.link;source.target='_blank';source.rel='noopener noreferrer';card.append(source)
   }
   node.append(card)
  }
 }
}
const loaded=loadContent().catch(()=>feeds.forEach(n=>n.replaceChildren(el('p',tr('Жүктеу қатесі|Ошибка загрузки|Unable to load content')))))
const tests=[
 [['4x + 6 = 34. x = ?',6,7,8,1],['3, 6, 12, 24, ?',36,42,48,2],['√81 + 4² = ?',25,23,21,0]],
 [['v = 8 m/s, t = 4 s. s = ?','12 m','32 m','2 m',1],['m = 5 kg, a = 3 m/s². F = ?','15 N','8 N','2 N',0]],
 [['1101₂ = ?₁₀',10,11,13,2],['Python: len([1, 3, 5, 7]) = ?',3,4,7,1]],
 [[tr('Судың химиялық формуласы қандай?|Какова химическая формула воды?|What is the chemical formula of water?'),'CO₂','H₂O','O₂',1],
  [tr('Фотосинтез кезінде өсімдік қандай газ бөледі?|Какой газ выделяют растения при фотосинтезе?|Which gas do plants release during photosynthesis?'),'O₂','N₂','CO₂',0]],
 [[tr('Қай сөз етістік?|Какое слово является глаголом?|Which word is a verb?'),tr('Кітап|Книга|Bookcase'),tr('Әдемі|Красивый|Beautiful'),tr('Оқыды|Читал|Reads'),2],
  [tr('«Абай жолы» роман-эпопеясының авторы кім?|Кто написал роман-эпопею «Путь Абая»?|Who wrote the novel The Path of Abai?'),tr('Мұхтар Әуезов|Мухтар Ауэзов|Mukhtar Auezov'),tr('Абай Құнанбайұлы|Абай Кунанбаев|Abai Kunanbaiuly'),tr('Сәкен Сейфуллин|Сакен Сейфуллин|Saken Seifullin'),0]],
 [[tr('Қазақстан қай жылы тәуелсіздігін жариялады?|В каком году Казахстан провозгласил независимость?|In which year did Kazakhstan declare independence?'),1986,1991,1995,1],
  [tr('Ақтау қай теңіздің жағасында орналасқан?|На берегу какого моря расположен Актау?|Which sea borders Aktau?'),tr('Арал|Аральское|Aral'),tr('Қара|Чёрное|Black'),tr('Каспий|Каспийское|Caspian'),2]]
]
// Keep the original indices for previously saved scores, including combined subjects.
tests[6]=[
 ['If I ___ you, I would take the train.','am','were','will be',1],
 ['She has lived in Aktau ___ 2020.','for','during','since',2]
]
tests[7]=[
 ['В каком слове пишется буква «и»?','ж…знь','ч…до','ч…шка',0],
 ['Выберите верную форму: «Мы подошли к …».','школу','школе','школой',1]
]
tests[8]=[
 ['Қай сөз туынды зат есім?','Тау','Бала','Балықшы',2],
 tests[4][1]
]
tests[9]=[
 tests[5][0],
 [tr('Қазақ хандығының негізін қалаған хандар кімдер?|Кто основал Казахское ханство?|Who founded the Kazakh Khanate?'),tr('Керей мен Жәнібек|Керей и Жанибек|Kerei and Zhanibek'),tr('Қасым мен Хақназар|Касым и Хакназар|Kasym and Haknazar'),tr('Есім мен Тәуке|Есим и Тауке|Esim and Tauke'),0]
]
tests[10]=[
 [tr('Мемлекеттің негізгі заңы қалай аталады?|Как называется основной закон государства?|What is the fundamental law of a state called?'),tr('Жарлық|Указ|Decree'),tr('Шарт|Договор|Contract'),tr('Конституция|Конституция|Constitution'),2],
 [tr('Сот төрелігін қай орган жүзеге асырады?|Какой орган осуществляет правосудие?|Which body administers justice?'),tr('Сот|Суд|Court'),tr('Парламент|Парламент|Parliament'),tr('Үкімет|Правительство|Government'),0]
]
tests[11]=[
 ['Ich fahre mit ___ Bus zur Schule.','den','dem','der',1],
 ['Gestern ___ wir ins Kino gegangen.','sind','haben','werden',0]
]
tests[12]=[
 ['«Кітап» сөзінің көпше түрін табыңыз.','Кітапты','Кітапқа','Кітаптар',2],
 ['Сөйлемді толықтырыңыз: «Мен мектепке күнде …».','барамын','барасың','барады',0]
]
tests[13]=[
 ['Nous ___ à la bibliothèque.','allez','allons','vont',1],
 ['Marie est ___ à Paris hier.','arrivé','arrivés','arrivée',2]
]
tests[14]=[
 tests[3][1],
 [tr('Өсімдік жасушасында фотосинтез қай органоидта жүреді?|В каком органоиде растительной клетки происходит фотосинтез?|Where does photosynthesis occur in a plant cell?'),tr('Ядрода|В ядре|Nucleus'),tr('Хлоропласта|В хлоропласте|Chloroplast'),tr('Рибосомада|В рибосоме|Ribosome'),1]
]
tests[15]=[
 tests[5][1],
 [tr('Экватордың географиялық ендігі қанша?|Какова географическая широта экватора?|What is the latitude of the equator?'),'0°','45°','90°',0]
]
tests[16]=[
 tests[3][0],
 [tr('Бір H₂SO₄ молекуласында барлығы неше атом бар?|Сколько всего атомов в одной молекуле H₂SO₄?|How many atoms are in one molecule of H₂SO₄?'),4,6,7,2]
]
const one=s=>document.querySelector(s),modal=one('dialog'),panel=one('#screen'),storeKey='caspian-daryn-practice-v1'
const legacySubjects={
 3:tr('Химия және биология|Химия и биология|Chemistry & biology'),
 4:tr('Тілдер және әдебиет|Языки и литература|Languages & literature'),
 5:tr('Тарих және география|История и география|History & geography')
}
const subject=i=>legacySubjects[i]??one('[data-test="'+i+'"]').closest('article').querySelector('h3').textContent
let results=[]
try{results=JSON.parse(localStorage.getItem(storeKey)||'[]').filter(r=>Number.isInteger(r.i)&&tests[r.i]&&Number.isInteger(r.score)&&typeof r.day==='string').slice(0,20)}catch{}
function save(){
 try{localStorage.setItem(storeKey,JSON.stringify(results))}catch{one('#my-results p').textContent=tr('Тек осы бетте|Только на этой странице|This page only')}
 showHistory()
}
function openPanel(...nodes){
 panel.replaceChildren(...nodes)
 const heading=panel.querySelector('h1,h2')
 if(heading)heading.id='dialog-title'
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
}
one('#close').onclick=()=>modal.close()
const scoreText=r=>r.score+' / '+tests[r.i].length
function certificate(r){
 const cert=el('section','','cert'),name=el('h2'),label=el('label',tr('Лақап ат|Псевдоним|Alias')),input=el('input')
 label.append(input);input.maxLength=40;input.oninput=()=>name.textContent=input.value
 cert.append(el('small','CASPIAN DARYN'),el('h1',tr('Қатысу сертификаты|Сертификат участия|Participation certificate')),name,el('p',tr('Сынақ тесті|Пробный тест|Practice test')+' · '+subject(r.i)),el('h2',scoreText(r)),el('p',r.day))
 const print=el('button',tr('Басып шығару|Печать|Print')+' / PDF')
 print.onclick=()=>window.print()
 openPanel(label,cert,print)
}
function showHistory(history=one('#history')){
 history.replaceChildren();one('#clear').hidden=!results.length
 for(const r of results){
  const card=el('article'),button=el('button',tr('Сертификат|Сертификат|Certificate'))
  button.onclick=()=>certificate(r)
  card.append(el('strong',subject(r.i)+' · '+scoreText(r)),el('small',r.day),button);history.append(card)
 }
}
one('#clear').onclick=()=>{if(confirm(tr('Тазалау керек пе?|Очистить историю?|Clear history?'))){results=[];save()}}
showHistory()
document.querySelectorAll('.practice').forEach(btn=>btn.onclick=()=>{
 const i=Number(btn.dataset.test),form=el('form')
 tests[i].forEach(([q,...a],j)=>{
  const group=el('fieldset');group.append(el('legend',(j+1)+'. '+q))
  a.slice(0,3).forEach((v,k)=>{
   const input=el('input'),label=el('label','','answer');input.type='radio';input.name='q'+j;input.value=k;input.required=true
   label.append(input,' '+v);group.append(label)
  });form.append(group)
 })
 form.append(el('button',tr('Аяқтау|Завершить|Finish')))
 form.onsubmit=event=>{
  event.preventDefault()
  const data=new FormData(form),score=tests[i].filter((q,j)=>Number(data.get('q'+j))===q[4]).length
  const r={i,score,day:new Date().toLocaleDateString('sv-SE')}
  results=[r,...results].slice(0,20);save();certificate(r)
 }
 openPanel(el('h2',subject(i)),form)
})

const sections=new Map()
function register(section,open){
 const heading=section.querySelector('h2')
 const trigger=el('button',heading.textContent,'section-trigger')
 trigger.setAttribute('aria-haspopup','dialog')
 trigger.onclick=open
 heading.replaceChildren(trigger)
 section.classList.add('interactive')
 section.addEventListener('click',e=>{
  if(!e.target.closest('button,a,input')&&!window.getSelection().toString())trigger.click()
 })
 sections.set('#'+section.id,open)
}
for(const feed of feeds){
 const section=feed.parentElement
 const title=section.querySelector('h2').textContent
 const preview=el('p',tr('Жүктелуде…|Загрузка…|Loading…'),'summary')
 feed.hidden=true
 section.append(preview)
 loaded.then(()=>preview.textContent=feed.dataset.feed==='events'&&plans.length?tr('Күнді таңдап, іс-шараларды қараңыз|Выберите день для просмотра событий|Select a day to view events'):(feed.querySelector('h3')||feed).textContent)
 register(section,()=>{
  const body=el('div',preview.textContent,'entries')
  openPanel(el('h2',title),body)
  loaded.then(()=>{
   body.replaceChildren(...Array.from(feed.children,node=>node.cloneNode(true)))
   if(feed.dataset.feed==='events'&&plans.length)calendar(body,true)
   if(feed.dataset.feed==='results')resultSearch(body)
  })
 })
}
const guide=one('#guide'),personal=one('#my-results')
register(guide,()=>{
 const choose=el('a',one('.hero-actions a').textContent,'btn')
 choose.href='#exams'
 choose.onclick=()=>{modal.close();one('#search').focus()}
 openPanel(el('h2',guide.querySelector('h2').textContent),guide.querySelector('p').cloneNode(true),choose)
})
register(personal,()=>{
 const list=el('div','','past-results')
 showHistory(list)
 if(!results.length)list.append(el('p',tr('Сіз әлі сынақ тапсырмадыңыз.|Вы ещё не проходили тесты.|You have no practice results yet.')))
 const clear=el('button',one('#clear').textContent)
 clear.hidden=!results.length
 clear.onclick=()=>{one('#clear').click();if(!results.length)modal.close()}
 openPanel(el('h2',personal.querySelector('h2').textContent),personal.querySelector('p').cloneNode(true),list,clear)
})
for(const link of document.querySelectorAll('a[href^="#"]')){
 const open=sections.get(link.hash)
 if(!open)continue
 link.setAttribute('aria-haspopup','dialog')
 link.addEventListener('click',e=>{
  if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return
  e.preventDefault()
  open()
 })
}
for(const card of document.querySelectorAll('[data-category]')){
 const start=card.querySelector('.practice')
 start.setAttribute('aria-haspopup','dialog')
 start.setAttribute('aria-label',card.querySelector('h3').textContent+' · '+start.textContent)
 card.addEventListener('click',e=>{if(!e.target.closest('button'))start.click()})
}
function openHash(){sections.get(location.hash)?.()}
window.addEventListener('hashchange',openHash)
openHash()

function resultSearch(body){
 const input=el('input'),list=el('div'),status=el('p')
 input.type='search'
 input.placeholder=tr('Олимпиада, сынып немесе күн|Олимпиада, класс или дата|Olympiad, grade or date')
 input.setAttribute('aria-label',input.placeholder)
 status.setAttribute('role','status')
 const rows=[]
 for(const key of ['results','protocols','winners']){
  const section=one('#'+key)
  for(const article of section.querySelectorAll('article')){
   const row=article.cloneNode(true)
   row.prepend(el('small',section.querySelector('h2').textContent+' · '))
   rows.push(row)
  }
 }
 function render(){
  const q=input.value.trim().toLowerCase()
  const matches=rows.filter(row=>row.textContent.toLowerCase().includes(q))
  list.replaceChildren(...matches)
  status.textContent=!rows.length?tr('Нәтижелер мен хаттамалар әлі жарияланған жоқ.|Результаты и протоколы ещё не опубликованы.|No results or protocols have been published yet.'):matches.length?'':tr('Ештеңе табылмады|Ничего не найдено|No matches')
 }
 input.oninput=render
 body.replaceChildren(input,status,list);render()
}
function aktauDay(now=new Date()){
 const parts=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Aqtau',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now)
 return ['year','month','day'].map(k=>parts.find(p=>p.type===k).value).join('-')
}
const monthNames=tr('Қаңтар Ақпан Наурыз Сәуір Мамыр Маусым Шілде Тамыз Қыркүйек Қазан Қараша Желтоқсан|Январь Февраль Март Апрель Май Июнь Июль Август Сентябрь Октябрь Ноябрь Декабрь|January February March April May June July August September October November December').split(' ')
const week=tr('Дс Сс Ср Бс Жм Сб Жс|Пн Вт Ср Чт Пт Сб Вс|Mo Tu We Th Fr Sa Su').split(' ')
function phase(e,day){return e.endDate<day?'past':e.date>day?'future':'current'}
function calendar(body,popup=false){
 const labels={all:tr('Барлығы|Все|All'),current:tr('Қазір|Сейчас|Ongoing'),future:tr('Алда|Предстоят|Upcoming'),past:tr('Өткен|Прошедшие|Past')}
 let today=aktauDay(),active='all',selected='',expanded=popup
 const month=new Date(today.slice(0,7)+'-01T12:00:00')
 const box=el('div','','planner'+(popup?' compact':'')),left=el('div','','datebox'),right=el('div','','agenda')
 const bar=el('div','','month'),prev=el('button','‹'),next=el('button','›'),title=el('strong')
 const grid=el('div','','dates'),filters=el('div','','plan-tabs'),list=el('div','','plan-list')
 const note=el('p',tr('Жоспар бойынша · Ақтау уақыты|По плану · Время Актау|Scheduled dates · Aktau time'),'plan-note')
 title.setAttribute('aria-live','polite')
 prev.setAttribute('aria-label',tr('Алдыңғы ай|Предыдущий месяц|Previous month'))
 next.setAttribute('aria-label',tr('Келесі ай|Следующий месяц|Next month'))
 bar.append(prev,title,next);left.append(bar,grid,note)
 const heading=el('h2',tr('Іс-шаралар жоспары|План мероприятий|Event schedule'))
 heading.id='schedule-title'
 if(!popup)right.append(heading)
 list.setAttribute('aria-live','polite')
 right.append(filters,list);box.append(left,right);body.replaceChildren(box);body.hidden=false
 function draw(){
  today=aktauDay()
  const year=month.getFullYear(),m=month.getMonth()
  const prefix=year+'-'+String(m+1).padStart(2,'0')+'-'
  const items=plans.filter(e=>e.date<=prefix+'31'&&e.endDate>=prefix+'01')
  title.textContent=monthNames[m]+' '+year
  grid.replaceChildren(...week.map(d=>el('small',d)))
  for(let i=0;i<(month.getDay()+6)%7;i++)grid.append(el('span'))
  for(let i=1;i<=new Date(year,m+1,0).getDate();i++){
   const day=prefix+String(i).padStart(2,'0')
   const matches=items.filter(e=>e.date<=day&&e.endDate>=day)
   const cell=el(matches.length?'button':'span',String(i))
   if(day===today)cell.setAttribute('aria-current','date')
   if(matches.length){
    cell.setAttribute('aria-pressed',String(day===selected))
    cell.setAttribute('aria-label',i+' '+title.textContent+' · '+matches.length)
    cell.onclick=()=>{selected=selected===day?'':day;active='all';expanded=popup||!!selected;draw();grid.querySelectorAll('button')[itemsDays.indexOf(day)]?.focus({preventScroll:true})}
    cell.dataset.day=day
   }
   grid.append(cell)
  }
  const itemsDays=Array.from(grid.querySelectorAll('button'),x=>x.dataset.day)
  filters.replaceChildren()
  for(const [key,label] of Object.entries(labels)){
   const n=items.filter(e=>key==='all'||phase(e,today)===key).length
   const btn=el('button',label+' · '+n)
   btn.setAttribute('aria-pressed',String(!selected&&key===active))
   btn.onclick=()=>{active=key;selected='';expanded=popup||key!=='all';draw();filters.querySelector('[aria-pressed=true]').focus({preventScroll:true})}
   filters.append(btn)
  }
  const rows=items.filter(e=>selected?e.date<=selected&&e.endDate>=selected:active==='all'||phase(e,today)===active)
  if(!selected)rows.sort((a,b)=>{
   const order={current:0,future:1,past:2},x=phase(a,today),y=phase(b,today)
   return order[x]-order[y]||(x==='past'?b.endDate.localeCompare(a.endDate):a.endDate.localeCompare(b.endDate))
  })
  list.replaceChildren()
  if(selected){
   const reset=el('button',Number(selected.slice(-2))+' · '+title.textContent+' ×','reset-day')
   reset.onclick=()=>{selected='';expanded=popup;draw();filters.firstChild.focus()}
   list.append(reset)
  }
  if(!rows.length)list.append(el('p',tr('Бұл таңдауға сәйкес іс-шара жоқ.|Нет событий по выбранному фильтру.|No events match this selection.')))
  const short=s=>Number(s.slice(-2))+'.'+s.slice(5,7)
  for(const e of rows.slice(0,expanded?rows.length:4)){
   const state=phase(e,today),row=el('div','','plan-row '+state),info=el('div')
   const when=e.date===e.endDate?short(e.date):short(e.date)+' – '+short(e.endDate)
   const dates=el('div','','plan-time')
   dates.append(el('strong',when),el('span',labels[state]))
   info.append(el('h3',tr(e.title)))
   if(e.venue)info.append(el('p',tr(e.venue),'venue'))
   if(e.description)info.append(el('p',tr(e.description)))
   if(/^documents\/[a-zA-Z0-9._-]+\.pdf$/.test(e.link)){const a=el('a','PDF');a.href=e.link;info.append(a)}
   row.append(dates,info);list.append(row)
  }
  if(!popup&&rows.length>4&&!selected&&active==='all'){
   const more=el('button',expanded?tr('Жинау|Свернуть|Show less'):tr('Барлығын көру|Показать все|Show all')+' ('+rows.length+')','plan-more')
   more.setAttribute('aria-expanded',String(expanded))
   more.onclick=()=>{expanded=!expanded;draw();if(!expanded)heading.scrollIntoView({block:'start'})}
   list.append(more)
  }
 }
 const move=n=>{month.setMonth(month.getMonth()+n);active='all';selected='';expanded=popup;draw()}
 prev.onclick=()=>move(-1);next.onclick=()=>move(1);draw()
 box.refreshDay=()=>{if(today!==aktauDay())draw()}
}
loaded.then(()=>{if(plans.length)calendar(one('#schedule'))})
setInterval(()=>document.querySelectorAll('.planner').forEach(p=>p.refreshDay()),60000)
const topic=one('#topic')
function findTopics(){
 const query=topic.value.trim().toLowerCase()
 let count=0
 for(const feed of feeds){
  const card=feed.parentElement
  const match=[card.querySelector('h2'),...feed.querySelectorAll('h3,.copy')].some(n=>n.textContent.toLowerCase().includes(query))
  card.hidden=!match
  one('.directory a[href="#'+card.id+'"]').hidden=!match
  if(match)count++
 }
 one('.information-layout').hidden=!count
 one('#matches').textContent=count?count+' / '+feeds.length:tr('Бөлім табылмады|Разделы не найдены|No sections found')
}
topic.addEventListener('input',findTopics)
loaded.then(findTopics)
