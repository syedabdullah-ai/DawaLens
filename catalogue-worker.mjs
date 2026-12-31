import {loadPyodide} from "https://cdn.jsdelivr.net/pyodide/v0.28.0/full/pyodide.mjs";
let ready=(async()=>{
 const py=await loadPyodide({indexURL:"https://cdn.jsdelivr.net/pyodide/v0.28.0/full/"});
 py.FS.mkdir("/catalogue");
 for(const path of ["rag.py","safety.py","drap_index.json","legacy_names.json","browser_api.py"]){
   const response=await fetch(new URL("backend/"+path,import.meta.url));if(!response.ok)throw Error("Catalogue resource unavailable");
   py.FS.writeFile("/catalogue/"+path,new Uint8Array(await response.arrayBuffer()));
 }
 py.runPython("import sys,json; sys.path.insert(0,'/catalogue'); import browser_api");
 return py;
})();
self.onmessage=async({data})=>{
 const {id,op,text}=data;
 try{
  const py=await ready;
  let result;
  if(op==="status")result=py.runPython("json.dumps(browser_api.status(),ensure_ascii=False)");
  else if(op==="query"||op==="review"){
   py.globals.set("qtext",String(text??"").slice(0,500));
   try{result=py.runPython(op==="query"?"json.dumps(browser_api.query(qtext),ensure_ascii=False)":"json.dumps(browser_api.review_transcript(qtext),ensure_ascii=False)");}
   finally{py.globals.delete("qtext")}
  }else throw Error("Unsupported operation");
  self.postMessage({id,result:JSON.parse(result)});
 }catch(e){self.postMessage({id,error:"Local catalogue unavailable. Please retry or use the source links."});}
};