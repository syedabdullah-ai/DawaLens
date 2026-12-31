(() => {
  const file=el("photoFile"), canvas=el("photoPreview"), panel=el("photoPanel");
  const status=el("photoStatus"), scan=el("scanPhoto"), entry=el("photoEntry");
  const review=el("reviewPhoto"), choices=el("photoChoices");
  const tr=(en,ur)=>document.documentElement.lang==="ur"?ur:en;
  let generation=0, controller;
  window.clearPhoto=()=>{
    generation++;
    controller?.abort();
    canvas.width=canvas.height=0;
    file.value=entry.value=el("photoText").value=status.textContent="";
    choices.replaceChildren();
    review.hidden=panel.hidden=true;
    scan.disabled=true;
  };
  el("choosePhoto").onclick=()=>file.click();
  el("removePhoto").onclick=()=>{window.clearPhoto();el("choosePhoto").focus();};
  file.onchange=async()=>{
    const selected=file.files[0];
    if(!selected)return;
    reset();
    term.value="";
    panel.hidden=false;
    const id=generation;
    if(!["image/jpeg","image/png","image/webp"].includes(selected.type)||selected.size>12582912){
      status.textContent=tr("Use a JPG, PNG or WebP under 12 MB.","۱۲ ایم بی سے چھوٹی تصویر منتخب کریں۔");
      return;
    }
    let image;
    try{
      image=await createImageBitmap(selected);
      if(id!==generation)return;
      const scale=Math.min(1,1800/Math.max(image.width,image.height));
      canvas.width=Math.round(scale*image.width);
      canvas.height=Math.round(scale*image.height);
      if(Math.min(canvas.width,canvas.height)<32)throw Error();
      const ctx=canvas.getContext("2d",{willReadFrequently:true});
      ctx.fillStyle="white";
      ctx.fillRect(0,0,canvas.width,canvas.height);
      ctx.drawImage(image,0,0,canvas.width,canvas.height);
      scan.disabled=false;
      scan.focus();
    }catch{
      if(id===generation)status.textContent=tr("Cannot read image. Choose a clear, larger photo.","واضح اور بڑی تصویر منتخب کریں۔");
    }finally{image?.close();}
  };
  scan.onclick=async()=>{
    const id=generation, w=canvas.width,h=canvas.height;
    scan.disabled=true;
    review.hidden=true;
    entry.value="";
    choices.replaceChildren();
    status.textContent=tr("Reading English print locally…","انگریزی عبارت پڑھی جا رہی ہے…");
    controller=new AbortController();
    const abort=controller;
    const timer=setTimeout(()=>abort.abort(),26000);
    try{
      const rgba=canvas.getContext("2d").getImageData(0,0,w,h).data;
      const pixels=new Uint8Array(w*h);
      for(let i=0;i<pixels.length;i++)pixels[i]=(77*rgba[i*4]+150*rgba[i*4+1]+29*rgba[i*4+2])>>8;
      const response=await fetch("/photo/read",{method:"POST",cache:"no-store",signal:abort.signal,
        headers:{"Content-Type":"application/octet-stream","X-Width":String(w),"X-Height":String(h),
        "X-DawaLens":"local","X-Photo-Consent":"yes"},body:pixels});
      const data=await response.json();
      if(id!==generation)return;
      if(!response.ok){status.textContent=data.detail||"Scan unavailable.";return;}
      el("photoText").value=data.text;
      review.hidden=false;
      status.textContent=tr("Text only. Check every character. A photo cannot verify a medicine.","یہ صرف عبارت ہے۔ ہر حرف پیکٹ سے ملائیں۔");
      const words=" "+data.text.toLowerCase().replace(/[^a-z0-9-]+/g," ")+" ";
      const found=new Set();
      for(const item of window.catalogItems||[]){
        for(const value of [item.name,item.code]){
          if(words.includes(" "+value.toLowerCase()+" "))found.add(value);
        }
      }
      for(const title of window.productTitles||[]){
        if(words.includes(" "+title.toLowerCase()+" "))found.add(title);
      }
      if(found.has("Valam") && /\bvalam[ -]+h\b/.test(words))found.delete("Valam");
      if(found.has("Valam-H Plus"))found.delete("Valam-H");
      for(const value of found){
        const b=document.createElement("button");
        b.textContent=value;
        b.onclick=()=>{entry.value=value;entry.focus();};
        choices.append(b);
      }
      entry.focus();
    }catch{
      if(id===generation)status.textContent=tr("Scan unavailable. Type the printed code instead.","اسکین دستیاب نہیں۔ کوڈ خود لکھیں۔");
    }finally{clearTimeout(timer);if(id===generation)scan.disabled=false;}
  };
  el("photoSearch").onclick=()=>{
    const value=entry.value.trim();
    if(!value){entry.focus();return;}
    term.value=value;
    search();
    term.focus();
  };
  el("locale").addEventListener("click",()=>{
    for(const [selector,en,ur] of [
      ["#choosePhoto span","Scan a photo","تصویر اسکین کریں"],
      ["#photoHint","Box or strip · English print · JPG, PNG or WebP","ڈبہ یا پٹی · انگریزی عبارت · JPG، PNG، WebP"],
      ["#scanPhoto","Read label locally","عبارت پڑھیں"],
      ["#removePhoto","Remove photo","تصویر ہٹائیں"],
      ["#privacyText","Remove personal details before scanning. Only grayscale pixels go to this computer. No photo is saved.","ذاتی معلومات پہلے ہٹا دیں۔ تصویر اسی کمپیوٹر پر پڑھی جاتی ہے اور محفوظ نہیں ہوتی۔"],
      ["label[for=photoText]","Detected text · check against the pack","عبارت کو پیکٹ سے ملائیں"],
      ["label[for=photoEntry]","Confirm one printed name or code","ایک نام یا کوڈ درج کریں"],
      ["#photoSearch","Confirm and search","تصدیق اور تلاش"]]){
      document.querySelector(selector).textContent=tr(en,ur);
    }
  });
})();
