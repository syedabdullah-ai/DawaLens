(()=>{"use strict";
let catalogue,asid=0;const pending=new Map();let audioWorker,voiceJob,ocrWorker,scriptPromise;
const rejectAll=()=>{for(const j of pending.values())j.reject(Error("Catalogue interrupted"));pending.clear()};
function catalogueCall(op,text){
 if(!catalogue){
  catalogue=new Worker(new URL("catalogue-worker.mjs",document.baseURI),{type:"module"});
  catalogue.onmessage=({data})=>{const j=pending.get(data.id);if(!j)return;pending.delete(data.id);clearTimeout(j.timer);data.error?j.reject(Error(data.error)):j.resolve(data.result)};
  catalogue.onerror=()=>{rejectAll();catalogue.terminate();catalogue=null};
 }
 return new Promise((resolve,reject)=>{const id=++asid;const timer=setTimeout(()=>{pending.delete(id);reject(Error("Catalogue loading timed out. Reload or retry."));},90000);pending.set(id,{resolve,reject,timer});catalogue.postMessage({id,op,text})});
}
function localVoice(){return window.speechSynthesis?.getVoices().find(v=>v.localService&&/^en/i.test(v.lang))}
function speak(text){const voice=localVoice();if(!voice)throw Error("No English on-device voice is available");window.speechSynthesis.cancel();const utterance=new SpeechSynthesisUtterance(text);utterance.voice=voice;utterance.lang=voice.lang;window.speechSynthesis.speak(utterance)}
function loadOCR(){
 if(window.Tesseract)return Promise.resolve();
 if(!scriptPromise)scriptPromise=new Promise((resolve,reject)=>{let sc=document.createElement("script");sc.src="https://cdn.jsdelivr.net/npm/tesseract.js@6.0.1/dist/tesseract.min.js";sc.onload=resolve;sc.onerror=()=>{scriptPromise=null;reject(Error("OCR library unavailable"))};document.head.append(sc)});
 return scriptPromise;
}
async function ocr(canvas,signal,progress){
 await loadOCR();if(signal?.aborted)throw Error("Cancelled");
 const worker=await Tesseract.createWorker("eng",1,{workerPath:"https://cdn.jsdelivr.net/npm/tesseract.js@6.0.1/dist/worker.min.js",corePath:"https://cdn.jsdelivr.net/npm/tesseract.js-core@6.0.0",logger:m=>{if(m.status==="recognizing text")progress?.(Math.round(m.progress*100))}});
 ocrWorker=worker;
 try{if(signal?.aborted)throw Error("Cancelled");const out=await worker.recognize(canvas);if(signal?.aborted)throw Error("Cancelled");return String(out.data.text||"").trim().slice(0,3000);}
 finally{if(ocrWorker===worker)ocrWorker=null;await worker.terminate().catch(()=>{})}
}
function cancelOCR(){if(ocrWorker){const w=ocrWorker;ocrWorker=null;w.terminate().catch(()=>{})}}
function cancelVoice(){if(audioWorker){audioWorker.terminate();audioWorker=null}if(voiceJob){voiceJob.reject(Error("Recording cancelled"));clearTimeout(voiceJob.timer);voiceJob=null}window.speechSynthesis?.cancel()}
async function pcm(blob){
 if(!blob||blob.size>2000000||!blob.size)throw Error("Unsupported recording");
 const ctx=new (window.AudioContext||window.webkitAudioContext)();
 try{const src=await ctx.decodeAudioData(await blob.arrayBuffer());if(src.duration>16||!src.duration)throw Error("Record up to 15 seconds");const out=new OfflineAudioContext(1,Math.ceil(src.duration*16000),16000);let b=out.createBufferSource();b.buffer=src;b.connect(out.destination);b.start();return (await out.startRendering()).getChannelData(0).slice();}
 finally{ctx.close().catch(()=>{})}
}
async function transcribe(blob,language,progress){
 if(voiceJob)throw Error("Voice is busy");
 const samples=await pcm(blob);
 if(!audioWorker){audioWorker=new Worker(new URL("voice-worker.mjs",document.baseURI),{type:"module"});audioWorker.onmessage=({data})=>{if(!voiceJob||voiceJob.id!==data.id)return;if("progress" in data){voiceJob.progress?.(data.progress);return}const j=voiceJob;voiceJob=null;clearTimeout(j.timer);data.error?j.reject(Error(data.error)):j.resolve(data.text)};audioWorker.onerror=()=>{cancelVoice()}}
 const text=await new Promise((resolve,reject)=>{const id=++asid,timer=setTimeout(()=>{cancelVoice();reject(Error("Model loading or transcription timed out"));},180000);voiceJob={id,resolve,reject,progress,timer};audioWorker.postMessage({id,samples,language},[samples.buffer])});
 return catalogueCall("review",text);
}
window.DawaBrowser={status:async()=>({...await catalogueCall("status"),speak:Boolean(localVoice()),transcribe:Boolean(window.Worker&&window.WebAssembly&&window.AudioContext)}),query:q=>catalogueCall("query",q),ocr,cancelOCR,transcribe,cancelVoice,speak,localVoice};
})();