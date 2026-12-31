"use strict";
const el = id => document.getElementById(id);
const term=el("term"), result=el("result"), mic=el("mic"), player=el("player"), read=el("read");
let epoch=0, pending, recording, timer, url, code, canPlay=false, canRecord=false;

async function request(path, options={}, timeout=30000) {
  const controller=new AbortController();
  pending=controller;
  const limit=setTimeout(()=>controller.abort(),timeout);
  try {
    const response=await fetch(path,{...options,signal:controller.signal,cache:"no-store"});
    if(!response.ok) {
      const data=await response.json().catch(()=>({}));
      throw new Error(data.detail || "Local service unavailable.");
    }
    return await (path==="/voice/speak"?response.blob():response.json());
  } finally { clearTimeout(limit); }
}
function post(path,body,headers={}) {
  return request(path,{method:"POST",headers:{"X-DawaLens":"local","Content-Type":"application/json",...headers},body},path.includes("transcribe")?240000:55000);
}
function stopAudio(){
  player.pause(); player.removeAttribute("src"); player.load(); player.hidden=true;
  if(url) URL.revokeObjectURL(url);
  url=null;
}
function release(rec){
  clearTimeout(timer);
  if(rec) rec.stream.getTracks().forEach(track=>track.stop());
  recording=null;
  mic.textContent=canRecord?"Start recording":"Recording unavailable";
}
function reset(){
  window.clearPhoto?.();
  epoch++;
  pending?.abort();
  if(recording?.state==="recording") recording.stop();
  release(recording);
  stopAudio();
  result.replaceChildren(); result.className="";
  read.hidden=true; read.disabled=false; mic.disabled=!canRecord;
  el("cancel").hidden=true; el("voice").textContent="";
}
function line(tag,text){
  const node=document.createElement(tag); node.textContent=text; result.append(node); return node;
}
function failure(error){
  return error.name==="AbortError"?"Request timed out. Try text lookup.":error instanceof TypeError?"Local service unavailable. Check the local server.":error.message;
}
function render(data){
  result.replaceChildren();
  if(data.category==="EMERGENCY") result.className="urgent";
  const ur=document.documentElement?.lang==="ur";
  const pk=data.label?.country==="PK";
  const headings=ur?
    {EMERGENCY:"فوری مدد لیں",NAME_ONLY:"ملتے ہوئے ریکارڈ",INDEX_ONLY:"صرف نام دستیاب ہے",IDENTITY:pk?"پاکستانی قیمت فہرست":"امریکی لیبل"}:
    {EMERGENCY:"Seek urgent help",NAME_ONLY:"Matching product records",INDEX_ONLY:"Name only",IDENTITY:pk?"Pakistan · DRAP price listing":"US label identity"};
  line("h2",headings[data.category]||(ur?"ریکارڈ دستیاب نہیں":"No supported record"));
  if(!ur || data.label) line("p",data.answer).dir="ltr";
  else line("p",({EMERGENCY:"فوری طور پر مقامی ایمرجنسی سروس سے رابطہ کریں۔ انتظار نہ کریں۔",NAME_ONLY:"نام کے مطابق ریکارڈ درج ہیں۔ پیکٹ پر مکمل نام، طاقت اور کوڈ ملائیں۔ یہ خوراک کی ہدایات نہیں ہیں۔"})[data.category]||"مصدقہ ریکارڈ دستیاب نہیں۔ ذاتی طبی سوال کے لیے مستند معالج سے رجوع کریں۔ ہنگامی صورت میں فوری مدد لیں۔");
  if(ur && data.manufacturer_summary){
    line("p",data.records[0].name==="Valam"?"کمپنی کے مطابق ویلم بلند فشارِ خون کے لیے ہے۔ ویلم ایچ میں ایک اضافی جزو ہے۔ پیکٹ پر نام اور طاقت ملائیں۔":"یہ تین اجزا والی الگ دوا ہے۔ پیکٹ پر پورا نام اور طاقت ملائیں۔");
  }
  if(data.english_term) line("p",(ur?"انگریزی نام":"English search term")+" · "+data.english_term);
  if(data.records || data.listings){
    for(const p of [...(data.records||[]),...(data.listings||[])]){
      const card=line("article","");
      card.className="product";
      card.dir="ltr";
      const add=(tag,text)=>{
        const node=document.createElement(tag);
        node.textContent=text;
        card.append(node);
        return node;
      };
      const local=p.country==="PK";
      if(p.source_type==="manufacturer"){
        add("small","PAKISTAN  /  CCL PHARMACEUTICALS");
        add("h3",p.name+" · "+p.form);
        add("p",p.ingredient);
        add("p","Pack "+p.pack+" · Leaflet revision date unconfirmed");
        const ref=add("a","CCL product leaflet (PDF) ↗");
        ref.href=p.source; ref.target="_blank"; ref.rel="noopener noreferrer";
        continue;
      }
      add("small",local?"PAKISTAN  /  DRAP":"UNITED STATES  /  DAILYMED");
      add("h3",p.name);
      if(p.ingredient) add("p",p.ingredient+" · "+p.form);
      add("p",local?p.manufacturer+" · "+p.pack:p.packager);
      add("p",local?"Price effective "+p.effective:"Updated "+p.updated+" · v"+p.version);
      if(p.ingredient){
        const open=add("button",p.code+"  →");
        open.onclick=()=>{term.value=p.code; search();};
      }else add("strong",p.code);
      const link=add("a",local?"DRAP price listing ↗":"DailyMed label ↗");
      link.href=p.source;link.target="_blank";link.rel="noopener noreferrer";
    }
  }else if(data.matches){
    for(const isPK of [true,false]){
      const group=data.matches.filter(c=>c.startsWith("PK ")===isPK);
      if(!group.length) continue;
      line("p",isPK?(ur?"پاکستانی رجسٹریشن":"Pakistan · registration"):(ur?"امریکی کوڈ":"US · product NDC"));
      for(const match of group){
        const button=line("button",match);
        button.dir="ltr";
        button.onclick=()=>{term.value=match; search();};
      }
    }
  }
  if(["INDEX_ONLY","UNSUPPORTED"].includes(data.category)){
    line("p",ur?"ہجے اور پیکٹ کا کوڈ دیکھیں۔ سرکاری فہرست خود کھولیں۔":"Check the spelling or scan the pack. Search the official directories manually. Your text is not sent to them.");
    for(const [name,href] of [["DRAP ↗","https://e.dra.gov.pk/public/price"],["DailyMed ↗","https://dailymed.nlm.nih.gov/dailymed/"]]){
      const link=line("a",name); link.href=href;link.target="_blank";link.rel="noopener noreferrer";
    }
  }
  if(data.label){
    const p=data.label;
    if(pk){
      line("p",(ur?"صنعت کار":"Manufacturer")+" · "+p.manufacturer+" · "+p.pack);
      line("p",(ur?"قیمت کے اطلاق کی تاریخ":"Price effective from")+" · "+p.effective);
      line("p",ur?"یہ قیمت کی فہرست ہے۔ موجودہ رجسٹریشن کی تصدیق نہیں ہے۔":"This price listing does not confirm current registration. Match the registration number on the source page.");
    }else{
      line("p",(ur?"پیک کرنے والا":"Packager")+" · "+p.packager+" — "+p.updated+" · v"+p.version);
    }
    line("p",ur?"طاقت شناخت کے لیے ہے، خوراک کی ہدایت نہیں۔":"Strength identifies this formulation. It is not a dosing instruction.");
    const source=line("a",(pk?"DRAP":"DailyMed")+(ur?" · بیرونی حوالہ ↗":" · View external source ↗"));
    source.href=p.source; source.target="_blank"; source.rel="noopener noreferrer";
    code=p.code; read.hidden=!canPlay;
    if(!canPlay) line("p","English audio unavailable.");
  }
}
async function search(){
  reset();
  const id=epoch;
  if(!term.value.trim()) return term.focus();
  result.textContent="Searching local records…";
  try{
    const data=await post("/ask",JSON.stringify({text:term.value.trim()}));
    if(id===epoch) render(data);
  }catch(error){if(id===epoch) result.textContent=failure(error);}
}
el("search").onsubmit=e=>{e.preventDefault();search();};
term.oninput=reset;
el("clear").onclick=()=>{reset();term.value="";term.focus();};
document.querySelectorAll(".chips button").forEach(button=>button.onclick=()=>{term.value=button.textContent;search();});
read.onclick=async()=>{
  const id=epoch;
  stopAudio(); read.disabled=true;
  try{
    const blob=await post("/voice/speak",JSON.stringify({text:code}),{"X-Voice-Consent":"yes"});
    if(id!==epoch) return;
    url=URL.createObjectURL(blob); player.src=url; player.hidden=false;
    await player.play();
  }catch(error){if(id===epoch) line("p","Playback unavailable. Use the text above.");}
  finally{if(id===epoch) read.disabled=false;}
};
el("cancel").onclick=reset;
mic.onclick=async()=>{
  if(recording){recording.stop();release(recording);mic.disabled=true;return;}
  reset();
  const id=epoch, language=el("language").value;
  term.value="";
  mic.disabled=true; el("cancel").hidden=false;
  let stream;
  try{
    stream=await navigator.mediaDevices.getUserMedia({audio:true});
    if(id!==epoch){stream.getTracks().forEach(t=>t.stop());return;}
    const mime=["audio/webm","audio/ogg","audio/mp4"].find(t=>MediaRecorder.isTypeSupported(t));
    if(!mime) throw new Error("Unsupported browser format");
    const rec=new MediaRecorder(stream,{mimeType:mime}), chunks=[];
    recording=rec;
    rec.ondataavailable=e=>chunks.push(e.data);
    rec.onstop=async()=>{
      if(id!==epoch) return;
      release(rec); mic.disabled=true;
      el("voice").textContent="Transcribing locally…";
      try{
        const data=await post("/voice/transcribe",new Blob(chunks,{type:mime}),{"Content-Type":mime,"X-Voice-Consent":"yes","X-Language":language});
        if(id!==epoch) return;
        term.value=data.text;
        el("voice").textContent="Check spelling and type product codes manually before searching.";
        if(data.english_term){
          el("voice").textContent+=(document.documentElement.lang==="ur"?" انگریزی نام: ":" English name: ")+data.english_term;
        }
        if(data.alert) render({category:"EMERGENCY",answer:data.alert});
        term.focus();
      }catch(error){if(id===epoch) el("voice").textContent=failure(error);}
      finally{if(id===epoch){mic.disabled=false;el("cancel").hidden=true;}}
    };
    rec.onerror=()=>{if(id===epoch){reset();el("voice").textContent="Recording failed.";}};
    rec.start();mic.disabled=false;mic.textContent="Stop recording";
    el("voice").textContent="Recording locally…";
    timer=setTimeout(()=>{if(recording===rec) mic.click();},15000);
  }catch(error){
    stream?.getTracks().forEach(t=>t.stop());
    if(id===epoch){reset();el("voice").textContent="Microphone denied or unavailable. Use text.";}
  }
};
document.querySelector("details").ontoggle=e=>{if(!e.target.open&&!el("cancel").hidden) reset();};
window.onpagehide=()=>{reset();term.value="";};
Promise.resolve().then(()=>request("/status")).then(data=>{
  el("service").textContent="Local library online";
  if(data.titles){
    window.productTitles=data.titles;
    const names=el("catalogNames");
    for(const title of new Set([...data.library.map(p=>p.name),...data.titles])){
      const option=document.createElement("option");
      option.value=title;
      names.append(option);
    }
  }
  if(data.library){
    if(window.displayLibrary) window.displayLibrary(data.library);
    else window.addEventListener("DOMContentLoaded",()=>window.displayLibrary(data.library),{once:true});
  }
  canPlay=data.speak;
  canRecord=Boolean(data.transcribe&&navigator.mediaDevices?.getUserMedia&&window.MediaRecorder);
  mic.disabled=!canRecord;
  if(!canRecord) mic.textContent="Recording unavailable";
}).catch(()=>{el("service").textContent="Local service unavailable";mic.textContent="Recording unavailable";});
