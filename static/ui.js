const search=document.querySelector('#search')
let category='0'
function filter(){
 let n=0
 for(const card of document.querySelectorAll('[data-category]')){
  card.hidden=(category!=='0' && category!==card.dataset.category)||!card.textContent.toLowerCase().includes(search.value.trim().toLowerCase())
  if(!card.hidden)n++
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

async function startArchive(){
 const el=id=>document.getElementById(id)
 const list=el('records')
 if(!list)return
 try{
  const embedded=el('snapshot')
  const data=embedded?JSON.parse(embedded.textContent):await (await fetch('/static/archive.json')).json()
  const city=el('region'),kind=el('kind'),year=el('year'),words=el('words')
  for(const y of new Set(data.map(r=>r[2].slice(0,4)))) year.add(new Option(y,y))
  let page=0,results=[],timer
  function render(){
   const pages=Math.ceil(results.length/6)
   el('total').textContent=results.length+' / '+data.length
   el('prev').disabled=!page
   el('next').disabled=page+1>=pages
   el('pos').textContent=(pages?page+1:0)+' / '+pages
   list.replaceChildren()
   for(const [source,type,date,title,body] of results.slice(page*6,page*6+6)){
    const card=document.createElement('details'),head=document.createElement('summary')
    const tag=document.createElement('small'),copy=document.createElement('p')
    tag.textContent=[city.options[source+1].text,kind.options[type+1].text,date].join('  ·  ')
    head.append(tag,document.createTextNode(title))
    copy.textContent=body||list.dataset.empty
    card.append(head,copy)
    list.append(card)
   }
  }
  function filterArchive(){
   const term=words.value.trim().toLowerCase()
   results=data.filter(([s,k,d,t,b])=>(!city.value||String(s)===city.value)&&(!kind.value||String(k)===kind.value)&&d.startsWith(year.value)&&(!term||t.toLowerCase().includes(term)||b.toLowerCase().includes(term)))
   page=0
   render()
  }
  for(const field of [city,kind,year])field.onchange=filterArchive
  words.oninput=()=>{clearTimeout(timer);timer=setTimeout(filterArchive,220)}
  el('prev').onclick=()=>{page--;render()}
  el('next').onclick=()=>{page++;render()}
  filterArchive()
 }catch{el('total').textContent=list.dataset.error}
}
startArchive()
