import {env,pipeline} from "https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1";
env.allowLocalModels=false;env.useBrowserCache=true;env.backends.onnx.wasm.numThreads=1;
let model;
self.onmessage=async({data})=>{
 const {id,samples,language}=data;
 try{
  if(!(samples instanceof Float32Array)||samples.length===0||samples.length>16*16000)throw Error("Invalid recording");
  if(!model)model=await pipeline("automatic-speech-recognition","Xenova/whisper-base",{revision:"6e0b766",device:"wasm",dtype:"q8",progress_callback:m=>{if(m.status==="progress")self.postMessage({id,progress:Math.round(m.progress||0)})}});
  const opts={task:"transcribe",return_timestamps:false};if(language!=="auto")opts.language=language==="ur"?"urdu":"english";
  const r=await model(samples,opts);self.postMessage({id,text:String(r.text||"").trim().slice(0,500)});
 }catch(e){self.postMessage({id,error:"On-device Whisper inference unavailable. Use text entry."});}
};