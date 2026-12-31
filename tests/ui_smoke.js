// Minimal DOM harness. Exercises client transitions, not rendering or hardware.
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const html=fs.readFileSync(path.join(__dirname,"../frontend/index.html"),"utf8");
const element=()=>({children:[],value:"",replaceChildren(){this.children=[]},append(x){this.children.push(x)},
  pause(){},load(){},removeAttribute(){},focus(){}});
const sections=new Map();
const nodes=Object.fromEntries([...html.matchAll(/ id="([^"]+)"/g)].map(m=>[m[1],element()]));
global.document={getElementById:id=>nodes[id],querySelectorAll:()=>[],querySelector:selector=>{if(!sections.has(selector))sections.set(selector,element());return sections.get(selector)},documentElement:{lang:'en'},createElement:element};
global.window={};
let response={speak:true,transcribe:false};
global.fetch=async()=>({ok:true,json:async()=>response});
nodes.scene.querySelector=element;
require("../frontend/app.js");
const vm=require('node:vm');
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../frontend/library.js'),'utf8'),{
  window,document,term:nodes.term,el:document.getElementById,reset:()=>nodes.clear.onclick()
});
window.displayLibrary([{name:"Silver Kite",code:"00000-000"}]);
assert.equal(nodes.codes.children[0].children[0].textContent,"00000-000");
nodes.locale.onclick();
assert.equal(document.documentElement.lang,"ur");
assert.equal(document.querySelector("main").dir,"rtl");
nodes.locale.onclick();
assert.equal(document.documentElement.lang,"en");
const wait=()=>new Promise(resolve=>setImmediate(resolve));
async function submit(){
  nodes.term.value="Fiction";
  nodes.search.onsubmit({preventDefault(){}});
  await wait();
}
(async()=>{
  await wait();
  assert.equal(nodes.mic.disabled,true);
  response={category:"EMERGENCY",answer:"Fictional alert"};
  await submit();
  assert.equal(nodes.result.className,"urgent");
  response={category:"NAME_ONLY",answer:"Example",matches:["00000-000"]};
  await submit();
  assert.equal(nodes.result.children.at(-1).textContent,"00000-000");
  response={category:"NAME_ONLY",answer:"Example",records:[],listings:[{name:"Silver Kite",country:"PK",manufacturer:"Example",pack:"10",effective:"2000-01-01",source:"https://example.invalid",code:"PK 000000"}]};
  await submit();
  const card=nodes.result.children.at(-1);
  assert.equal(card.children[1].textContent,"Silver Kite");
  assert.equal(card.children.at(-1).rel,"noopener noreferrer");
  response={category:"IDENTITY",answer:"Test",label:{code:"00000-000",source:"https://example.invalid"}};
  await submit();
  assert.equal(nodes.read.hidden,false);
  assert.equal(nodes.result.children.at(-1).rel,"noopener noreferrer");
  nodes.clear.onclick();
  assert.equal(nodes.term.value,"");
  assert.equal(nodes.read.hidden,true);
  global.fetch=async()=>{throw new TypeError()};
  await submit();
  assert.match(nodes.result.textContent,/unavailable/);
  console.log("UI state smoke passed");
})();
