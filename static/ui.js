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
