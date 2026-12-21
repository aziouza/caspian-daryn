const assert=require("node:assert/strict");
const vm=require("node:vm");
const fs=require("node:fs");
const elements={};
function element(){
  return {children:[],classList:{toggle(){}},append(...items){this.children.push(...items)},
    replaceChildren(){this.children=[]},addEventListener(name,fn){this[name]=fn}};
}
const get=id=>elements[id]??=element();
const links=["kk","ru","en"].map(lang=>({dataset:{lang}}));
const a="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", b="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const location={href:"https://example.org/verify/?lang=en",hash:"",search:"?lang=en"};
const pending=[];
const window=element();
vm.runInNewContext(fs.readFileSync(__dirname+"/../certificates/verify.js","utf8"),{
  document:{getElementById:get,createElement:element,querySelectorAll:()=>links},
  location,window,URL,URLSearchParams,history:{replaceState(_,__,url){location.href=url}},
  CDL:{valid:"valid",revoked:"revoked",invalid:"invalid"},
  CD:{configured:()=>true,uuid:/^[a-f0-9-]{36}$/i,api:()=>new Promise(resolve=>pending.push(resolve))}
});
async function run(){
  const input=get("code"),submit=()=>get("verify-form").submit({preventDefault(){}});
  input.value=a;submit();
  input.value=b;input.input();submit();
  pending[1]({status:"revoked"});await new Promise(setImmediate);
  pending[0]({status:"valid",recipient:"Old"});await new Promise(setImmediate);
  assert.equal(get("result-title").textContent,"revoked");
  assert.equal(get("details").children.length,0);
  assert(links.every(l=>l.href.endsWith("#code="+b)));
  location.hash="#code="+a;window.hashchange();
  pending[2]({status:"valid",recipient:"Test"});await new Promise(setImmediate);
  assert.equal(get("details").children.length,1);
  input.value="";input.input();
  assert(get("result").hidden);
  assert.equal(get("details").children.length,0);
  assert(links.every(l=>!l.href.includes("#")));
  console.log("PASS: stale response, QR navigation, language links, clear details");
}
run().catch(e=>{console.error(e);process.exitCode=1});

