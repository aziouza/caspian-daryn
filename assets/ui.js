const requested=new URLSearchParams(location.search).get('view')
const view=['info','practice'].includes(requested)?requested:location.hash==='#exams'?'practice':'home'
for(const node of document.querySelectorAll('.hero,.quick,.briefing,.service-links'))node.hidden=view!=='home'
for(const id of ['exams','guide','my-results'])document.getElementById(id).hidden=view!=='practice'
document.getElementById('info-page').hidden=view!=='info'
const activeRoute=document.querySelector('[data-route="'+view+'"]')
activeRoute.setAttribute('aria-current','page')
if(view!=='home'){
 document.title=activeRoute.textContent+' · Caspian Daryn'
 const title=document.querySelector(view==='info'?'.library h2':'#exams h2')
 const heading=document.createElement('h1')
 heading.textContent=title.textContent
 title.replaceWith(heading)
 for(const link of document.querySelectorAll('.languages a'))link.search='?view='+view
}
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
const directory=document.querySelector('#directory'),directoryToggle=document.querySelector('#directory-toggle')
const narrowDirectory=window.matchMedia('(max-width: 980px)')
function setDirectory(open){
 directory.hidden=narrowDirectory.matches&&!open
 directoryToggle.hidden=!narrowDirectory.matches
 directoryToggle.setAttribute('aria-expanded',String(!directory.hidden))
}
directoryToggle.onclick=()=>setDirectory(directory.hidden)
narrowDirectory.addEventListener('change',()=>setDirectory(false))
setDirectory(false)
const emptyFeed={
 contact:'Ресми байланыс деректері әлі жарияланған жоқ.|Официальные контакты пока не опубликованы.|Official contact details have not been published yet.',
 results:'Жария нәтижелер әлі жарияланған жоқ.|Публичные результаты пока не опубликованы.|No public results have been published yet.',
 protocols:'Хаттамалар әлі жарияланған жоқ.|Протоколы пока не опубликованы.|No protocols have been published yet.',
 winners:'Жеңімпаздар туралы ақпарат әлі жарияланған жоқ.|Информация о победителях пока не опубликована.|Winner information has not been published yet.'
}
let contentAvailable=false
async function loadContent(){
 const response=await fetch('data/content.json',{cache:'no-cache'})
 if(!response.ok)throw Error()
 const data=await response.json()
 plans=(data.events||[]).filter(e=>e.date).map(e=>({...e,endDate:e.endDate||e.date})).sort((a,b)=>a.date.localeCompare(b.date))
 for(const node of feeds){
  const key=node.dataset.feed
  const rows=(data[key]||[]).sort((a,b)=>(key==='events'?1:-1)*(a.date||'').localeCompare(b.date||''))
  if(!rows.length)node.append(el('p',tr(emptyFeed[key]||'Әзірге жарияланым жоқ.|Публикаций пока нет.|No entries published yet.')))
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
const loaded=loadContent().then(()=>{contentAvailable=true}).catch(()=>feeds.forEach(n=>n.replaceChildren(el('p',tr('Жүктеу қатесі|Ошибка загрузки|Unable to load content')))))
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

// Additional practice questions. Answer indices are zero-based.
const extra={
 0:[
  ['3(x − 2) = 21. x = ?',7,9,8,1],
  ['2⁵ − 3² = ?',23,25,19,0],
  ['15% × 240 = ?',24,32,36,2],
  ['x + y = 12, x − y = 4. xy = ?',24,32,36,1],
  ['1/3 + 1/6 = ?','1/2','2/9','1/9',0],
  ['2, 5, 10, 17, 26, ?',35,36,37,2]],
 1:[
  ['U = 12 V, R = 4 Ω. I = ?','3 A','48 A','8 A',0],
  ['m = 2 kg, v = 5 m/s. Eₖ = ?','10 J','25 J','50 J',1],
  ['f = 50 Hz. T = ?','0.2 s','2 s','0.02 s',2],
  ['ρ = 800 kg/m³, V = 0.5 m³. m = ?','400 kg','1600 kg','80 kg',0]],
 2:[
  ['Python: 17 % 5 = ?',3,2,1,1],
  ['101₂ + 11₂ = ?₂','1000','111','110',0],
  ['Python: sum(range(1, 5)) = ?',15,6,10,2],
  ['Python: "Aktau"[1:3] = ?','Ak','kt','kta',1]],
 6:[
  ['The book ___ by my sister last year.','wrote','was written','has written',1],
  ['Neither of the two keys ___ the door.','opens','opening','to open',0],
  ['By the time we arrived, the train ___ already left.','has','is','had',2],
  ['Which noun is uncountable in standard English?','suitcase','advice','ticket',1]],
 7:[
  ['Укажите антоним слова «узкий».','Тесный','Широкий','Длинный',1],
  ['В каком слове нужен мягкий знак на конце?','Ноч…','Врач…','Плащ…',0],
  ['Какое слово является наречием?','Бег','Быстрый','Быстро',2],
  ['Какое слово стоит в творительном падеже?','Книгу','Книгой','Книге',1]],
 8:[
  ['Қай сөзде тәуелдік жалғауы бар?','Дәптерім','Дәптерлер','Дәптерге',0],
  ['«Менің атым Қожа» повесін кім жазған?','Сәкен Сейфуллин','Бердібек Соқпақбаев','Ілияс Жансүгіров',1],
  ['Қайсысы қос сөз?','Балабақша','Көкшетау','Ата-ана',2],
  ['«Құлагер» поэмасының авторы кім?','Ілияс Жансүгіров','Мағжан Жұмабаев','Абай Құнанбайұлы',0]],
 9:[
  ['Теңге қай жылы айналымға енгізілді?|В каком году ввели тенге?|When was the tenge introduced?',1991,1993,1998,1],
  ['Қай қала бұрын Ақмола деп аталған?|Какой город раньше назывался Акмолой?|Which city was once called Akmola?','Астана|Астана|Astana','Ақтау|Актау|Aktau','Алматы|Алматы|Almaty',0],
  ['«Алтын адам» алғаш қай қорғаннан табылды?|В каком кургане впервые нашли «Золотого человека»?|Where was the first Golden Man discovered?','Берел|Берель|Berel','Бесшатыр|Бесшатыр|Besshatyr','Есік|Иссык|Issyk',2],
  ['Қазақстан БҰҰ-ға қай жылы кірді?|В каком году Казахстан вступил в ООН?|When did Kazakhstan join the UN?',1995,1992,2001,1]],
 10:[
  ['Заң шығарушы органды таңдаңыз.|Выберите законодательный орган.|Which body makes laws?','Парламент|Парламент|Parliament','Сот|Суд|Court','Үкімет|Правительство|Government',0],
  ['Қайсысы жеке басты куәландыратын құжат?|Что удостоверяет личность?|Which is an identity document?','Чек|Чек|Receipt','Паспорт|Паспорт|Passport','Билет|Билет|Ticket',1],
  ['Сайлауда дауыс беру қандай құқыққа жатады?|К каким правам относится право голоса на выборах?|Voting in elections is an example of which kind of right?','Мәдени|Культурное|Cultural','Экономикалық|Экономическое|Economic','Саяси|Политическое|Political',2],
  ['Еңбек шартын кімдер жасасады?|Кто заключает трудовой договор?|Who enters into an employment contract?','Жұмыскер мен жұмыс беруші|Работник и работодатель|Employee and employer','Сатушы мен сатып алушы|Продавец и покупатель|Seller and buyer','Автор мен оқырман|Автор и читатель|Author and reader',0]],
 11:[
  ['Er ___ jeden Tag ein Buch.','liest','lesen','lest',0],
  ['Das ist ___ Apfel.','eine','ein','einen',1],
  ['Wir bleiben zu Hause, weil es ___.','regnen','regne','regnet',2],
  ['Wie lautet der Nominativ Plural von „das Kind“?','Kinder','Kinde','Kindern',0]],
 12:[
  ['«Үлкен» сөзінің антонимін табыңыз.','Биік','Кіші','Ұзын',1],
  ['«Сенің ... қайда?»','кітабың','кітабым','кітабы',0],
  ['Қай сөз «қашан?» деген сұраққа жауап береді?','Мектеп','Жасыл','Кеше',2],
  ['«Мы живём в Актау» сөйлемінің аудармасын табыңыз.','Біз Ақтауға барамыз.','Біз Ақтауда тұрамыз.','Біз Ақтаудан келдік.',1]],
 13:[
  ['Je voudrais ___ eau.','de l’','du','de la',0],
  ['Tu ___ quel âge ?','es','as','a',1],
  ['Elles sont très ___.','heureux','heureuse','heureuses',2],
  ['Hier, nous ___ un film.','avons vu','sommes vu','voyons',0]],
 14:[
  ['Адам жүрегінде неше қуыс бар?|Сколько камер в сердце человека?|How many chambers does a human heart have?',2,3,4,2],
  ['ДНҚ-да аденин қай негізбен жұптасады?|С каким основанием соединяется аденин в ДНК?|Which base pairs with adenine in DNA?','Тимин|Тимин|Thymine','Гуанин|Гуанин|Guanine','Цитозин|Цитозин|Cytosine',0],
  ['Қанның қай жасушалары оттегін тасымалдайды?|Какие клетки крови переносят кислород?|Which blood cells transport oxygen?','Лейкоциттер|Лейкоциты|White blood cells','Эритроциттер|Эритроциты|Red blood cells','Тромбоциттер|Тромбоциты|Platelets',1],
  ['Қай жануар сүтқоректі?|Какое животное относится к млекопитающим?|Which animal is a mammal?','Акула|Акула|Shark','Сазан|Сазан|Carp','Дельфин|Дельфин|Dolphin',2]],
 15:[
  ['Ең үлкен мұхит қайсы?|Какой океан самый большой?|Which ocean is the largest?','Тынық|Тихий|Pacific','Атлант|Атлантический|Atlantic','Үнді|Индийский|Indian',0],
  ['1:100 000 масштабында картадағы 3 см неше км?|Сколько км составляют 3 см на карте масштаба 1:100 000?|At 1:100,000 scale, how many km do 3 cm represent?',30,3,300,1],
  ['Бастапқы меридианның бойлығы қандай?|Какова долгота нулевого меридиана?|What is the longitude of the prime meridian?','90°','180°','0°',2],
  ['Сахара қай құрлықта орналасқан?|На каком материке находится Сахара?|On which continent is the Sahara?','Африка|Африка|Africa','Аустралия|Австралия|Australia','Еуразия|Евразия|Eurasia',0]],
 16:[
  ['NaCl құрамындағы Na қай элемент?|Какой элемент обозначен Na в NaCl?|Which element is Na in NaCl?','Натрий|Натрий|Sodium','Азот|Азот|Nitrogen','Неон|Неон|Neon',0],
  ['2H₂ + O₂ → ?H₂O',1,2,4,1],
  ['O₂ молекуласының салыстырмалы молекулалық массасы қандай? (Ar(O) = 16)|Какова относительная молекулярная масса O₂ при Ar(O) = 16?|What is the relative molecular mass of O₂ if Ar(O) = 16?',8,16,32,2],
  ['Қайсысы қышқыл?|Какая формула обозначает кислоту?|Which formula represents an acid?','H₂SO₄','NaOH','NaCl',0]]
}
const recentQuestions=new Map()
function shuffle(values){
 for(let i=values.length-1;i>0;i--){
  const j=Math.floor(Math.random()*(i+1))
  ;[values[i],values[j]]=[values[j],values[i]]
 }
 return values
}
function drawQuestions(id){
 const base=tests[id],bank=base.concat(extra[id]||[])
 const count=base.length+1
 const key='caspian-practice-draw-v1-'+id
 let last=recentQuestions.get(id)||[]
 try{
  const stored=JSON.parse(localStorage.getItem(key))
  if(Array.isArray(stored)&&stored.every(i=>Number.isInteger(i)&&i>=0&&i<bank.length))last=stored
 }catch{}
 const all=bank.map((_,i)=>i)
 const indices=shuffle(all.filter(i=>!last.includes(i))).concat(shuffle(all.filter(i=>last.includes(i)))).slice(0,count)
 recentQuestions.set(id,indices)
 try{localStorage.setItem(key,JSON.stringify(indices))}catch{}
 return indices.map(i=>{
  const [prompt,a,b,c,correct]=bank[i]
  const order=shuffle([0,1,2])
  const local=x=>typeof x==='string'?tr(x):x
  return [local(prompt),...order.map(j=>local([a,b,c][j])),order.indexOf(correct)]
 })
}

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
// Close only a primary pointer gesture that starts and ends on the backdrop.
// Clicking padding or selecting/dragging text inside the panel must not close it.
let backdropStart=false
function onBackdrop(event){
 if(event.target!==modal)return false
 const rect=modal.getBoundingClientRect()
 return event.clientX<rect.left||event.clientX>=rect.right||event.clientY<rect.top||event.clientY>=rect.bottom
}
modal.addEventListener('pointerdown',event=>{backdropStart=event.isPrimary&&event.button===0&&onBackdrop(event)})
modal.addEventListener('pointercancel',()=>{backdropStart=false})
modal.addEventListener('close',()=>{backdropStart=false})
modal.addEventListener('click',event=>{
 const dismiss=backdropStart&&onBackdrop(event)
 backdropStart=false
 if(dismiss&&modal.open)modal.close()
})
const scoreText=r=>r.score+' / '+(Number.isInteger(r.total)&&r.total>=r.score?r.total:tests[r.i].length)
function certificate(r){
 const cert=el('section','','cert')
 cert.append(el('small','CASPIAN DARYN'),el('h1',tr('Сынаққа қатысу сертификаты|Сертификат участия в пробном тесте|Practice participation certificate')),el('p',tr('РЕСМИ ҚҰЖАТ ЕМЕС|НЕОФИЦИАЛЬНЫЙ ДОКУМЕНТ|UNOFFICIAL · NOT AN OFFICIAL DOCUMENT')),el('p',tr('Сынақ тесті|Пробный тест|Practice test')+' · '+subject(r.i)),el('h2',scoreText(r)),el('p',r.day))
 const print=el('button',tr('Басып шығару|Печать|Print')+' / PDF')
 print.onclick=()=>window.print()
 openPanel(cert,print)
}
function showHistory(history=one('#history')){
 history.replaceChildren();one('#clear').hidden=!results.length
 for(const r of results){
  const card=el('article'),button=el('button',tr('Сертификат|Сертификат|Certificate'))
  button.onclick=()=>certificate(r)
  card.append(el('strong',subject(r.i)+' · '+scoreText(r)),el('small',r.day),button);history.append(card)
 }
}
function confirmClear(){
 const cancel=el('button',tr('Бас тарту|Отмена|Cancel'),'secondary')
 const clear=el('button',tr('Тазалау|Очистить|Clear'),'danger')
 clear.id='confirm-clear'
 cancel.id='cancel-clear'
 cancel.onclick=()=>modal.close()
 clear.onclick=()=>{results=[];save();modal.close()}
 const actions=el('div','','row confirmation-actions')
 actions.append(cancel,clear)
 openPanel(el('h2',tr('Тарихты тазалау керек пе?|Очистить историю?|Clear history?')),el('p',tr('Осы браузердегі барлық сынақ нәтижелері жойылады.|Все результаты пробных тестов в этом браузере будут удалены.|All practice results stored in this browser will be deleted.')),actions)
 cancel.focus()
}
one('#clear').onclick=confirmClear
showHistory()
document.querySelectorAll('.practice').forEach(btn=>btn.onclick=()=>{
 const i=Number(btn.dataset.test),form=el('form')
 const questions=drawQuestions(i)
 questions.forEach(([q,...a],j)=>{
  const group=el('fieldset');group.append(el('legend',(j+1)+'. '+q))
  a.slice(0,3).forEach((v,k)=>{
   const input=el('input'),label=el('label','','answer');input.type='radio';input.name='q'+j;input.value=k;input.required=true
   label.append(input,' '+v);group.append(label)
  });form.append(group)
 })
 form.append(el('button',tr('Аяқтау|Завершить|Finish')))
 form.onsubmit=event=>{
  event.preventDefault()
  const data=new FormData(form),score=questions.filter((q,j)=>Number(data.get('q'+j))===q[4]).length
  const r={i,score,total:questions.length,day:new Date().toLocaleDateString('sv-SE')}
  results=[r,...results].slice(0,20);save();certificate(r)
 }
 openPanel(el('h2',subject(i)),form)
})


async function showBooks(body){
 const materials=el('details'),summary=el('summary',tr('Олимпиада материалдары|Материалы олимпиад|Olympiad materials'))
 materials.append(summary,...body.children)
 const intro=el('p',tr('Ұлттық академиялық кітапхана мен ҚазҰЭК жинағы. Кітаптар жаңа бетте ашылады.|Подборка Национальной академической библиотеки и КазНЭБ. Книги откроются в новой вкладке.|National Academic Library and KazNEB collection. Books open in a new tab.'))
 const external=(label,url)=>{
  const a=el('a',label+' ↗','link')
  a.href=url;a.target='_blank';a.rel='noopener noreferrer'
  return a
 }
 const sources=el('div','','row')
 sources.append(external('NABRK','https://old.nabrk.kz/kk'),external('KazNEB','https://kazneb.kz/kk'),external(tr('Түпнұсқа тізім|Исходный список|Original list'),'https://old.nabrk.kz/kk/page/100-en-tanymal-kitap'))
 const list=el('div'),status=el('p',tr('Жүктелуде…|Загрузка…|Loading…'))
 status.setAttribute('role','status')
 body.replaceChildren(materials,el('h3',tr('100 ең танымал кітап|100 популярных книг|100 popular books')),intro,sources,status,list)
 try{
  const response=await fetch('data/books.json?v=1')
  if(!response.ok)throw Error()
  const {books}=await response.json()
  const search=el('input')
  search.type='search';search.placeholder=tr('Кітап немесе автор|Название или автор|Title or author')
  search.setAttribute('aria-label',search.placeholder)
  status.before(search)
  const more=el('button',tr('Тағы көрсету|Показать ещё|Show more'))
  body.append(more)
  let rows,shown
  function next(){
   for(const [title,urls] of rows.slice(shown,shown+10)){
    const card=el('article')
    card.append(el('h3',title))
    const links=urls.filter(url=>/^https:\/\/(?:old\.nabrk|kazneb)\.kz\//.test(url))
    if(!links.length)card.append(el('p',tr('Тек каталогта|Только в каталоге|Catalogue only')+' · 2010 · Л 2018/74'))
    else{
     const read=external(tr('Оқу|Читать|Read'),links[0])
     const actions=el('div','','row')
     actions.append(read)
     if(links.length>1){
      const select=el('select')
      select.setAttribute('aria-label',tr('Нұсқа|Версия|Version')+' · '+title)
      links.forEach((url,i)=>select.append(new Option(tr('Нұсқа|Версия|Version')+' '+(i+1)+' · '+new URL(url).hostname,url)))
      select.onchange=()=>read.href=select.value
      actions.prepend(select)
     }else actions.prepend(el('small',new URL(links[0]).hostname))
     card.append(actions)
    }
    list.append(card)
   }
   shown=list.children.length
   more.hidden=shown>=rows.length
   status.textContent=tr('Табылды|Найдено|Matches')+' · '+rows.length+' / '+books.length
  }
  search.oninput=()=>{
   rows=books.filter(([name])=>name.toLowerCase().includes(search.value.trim().toLowerCase()))
   list.replaceChildren();shown=0;next()
  }
  more.onclick=next
  search.oninput()
 }catch{status.textContent=tr('Кітаптар тізімін жоғарыдағы сілтемеден ашыңыз.|Откройте список по ссылке выше.|Use the original list above.')}
}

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
 loaded.then(()=>preview.textContent=feed.dataset.feed==='resources'?tr('100 кітап және олимпиада материалдары|100 книг и материалы олимпиад|100 books and olympiad materials'):feed.dataset.feed==='events'&&plans.length?tr('Күнді таңдап, іс-шараларды қараңыз|Выберите день для просмотра событий|Select a day to view events'):(feed.querySelector('h3')||feed).textContent)
 register(section,()=>{
  const body=el('div',preview.textContent,'entries')
  openPanel(el('h2',title),body)
  loaded.then(()=>{
   body.replaceChildren(...Array.from(feed.children,node=>node.cloneNode(true)))
   if(feed.dataset.feed==='events'&&plans.length)calendar(body,true)
   if(feed.dataset.feed==='results'&&contentAvailable)resultSearch(body)
   if(feed.dataset.feed==='resources')showBooks(body)
  })
 })
}
const guide=one('#guide'),personal=one('#my-results')
register(guide,()=>{
 const choose=el('a',one('.hero-actions a').textContent,'btn')
 choose.href=view==='practice'?'#exams':one('[data-route="practice"]').href
 choose.onclick=()=>{modal.close();one('#search').focus()}
 openPanel(el('h2',guide.querySelector('h2').textContent),guide.querySelector('p').cloneNode(true),choose)
})
register(personal,()=>{
 const list=el('div','','past-results')
 showHistory(list)
 if(!results.length)list.append(el('p',tr('Сіз әлі сынақ тапсырмадыңыз.|Вы ещё не проходили тесты.|You have no practice results yet.')))
 const clear=el('button',one('#clear').textContent)
 clear.hidden=!results.length
 clear.onclick=confirmClear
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
  status.textContent=!rows.length?tr('Нәтижелер, хаттамалар және жеңімпаздар туралы ақпарат әлі жарияланған жоқ.|Результаты, протоколы и сведения о победителях пока не опубликованы.|No results, protocols or winner information have been published yet.'):matches.length?'':tr('Ештеңе табылмады|Ничего не найдено|No matches')
 }
 input.oninput=render
 body.replaceChildren(...(rows.length?[input,status,list]:[status]));render()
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
loaded.then(()=>{if(view==='home'&&plans.length)calendar(one('#schedule'))})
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


function renderBriefing(){
 const headline=one('#headlines'),upcoming=one('#upcoming')
 const news=Array.from(one('[data-feed="news"]').children).slice(0,2)
 headline.replaceChildren(...news.map(node=>node.cloneNode(true)))
 const today=aktauDay()
 const active=plans.filter(e=>e.date<=today&&today<=e.endDate)
 const next=plans.filter(e=>e.date>today)
 const rows=[...active.slice(0,next.length?1:2),...next].slice(0,2)
 upcoming.replaceChildren()
 if(!rows.length)upcoming.append(el('p',tr('Жаңа іс-шаралар әзірге жарияланған жоқ.|Новых мероприятий пока нет.|No upcoming events published.')))
 for(const row of rows){
  const item=el('a','','event-link')
  item.href='#events'
  item.onclick=e=>{if(!e.ctrlKey&&!e.metaKey){e.preventDefault();sections.get('#events')()}}
  const date=s=>s.split('-').reverse().join('.')
  const when=row.date===row.endDate?date(row.date):date(row.date)+' – '+date(row.endDate)
  item.append(el('small',when),el('strong',tr(row.title)))
  upcoming.append(item)
 }
}
if(view==='home')loaded.then(renderBriefing)
