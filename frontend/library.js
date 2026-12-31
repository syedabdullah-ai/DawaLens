// Localised interface copy. Keep label text and codes in the source language.
window.displayLibrary = items => {
  window.catalogItems=items;
  const target=document.getElementById("codes");
  for(const item of items){
    const button=document.createElement("button");
    const code=document.createElement("b");
    code.textContent=item.code;
    button.textContent=item.name;
    button.className=item.code.startsWith("PK ")?"pk":"us";
    button.append(code);
    button.onclick=()=>{
      term.value=item.code;
      search();
      term.focus();
      term.scrollIntoView({block:"center"});
    };
    target.append(button);
  }
};
const labels=[
  ["h1","لیبل کو غور سے پڑھیں۔"],
  [".hero small","تعلیمی نمونہ  /  پاکستان اور امریکہ"],
  [".hero p","پاکستانی اور امریکی مصنوعات کے کوڈ کا موازنہ کریں۔ یہاں طبی مشورہ یا مقامی متبادل فراہم نہیں کیے جاتے۔"],
  ["label[for=term]","دوا کا نام یا پاکستانی یا امریکی کوڈ"],
  ["#find","تلاش"],["#clear","صاف کریں"],
  ["#hint","صرف نام یا کوڈ لکھیں۔ ذاتی یا طبی تفصیلات درج نہ کریں۔"],
  [".chips span","مثالیں"],[".panel summary","آواز سے تلاش"],
  [".panel details p","مقامی ریکارڈنگ ۱۵ سیکنڈ تک ہے۔ تلاش سے پہلے تحریر پڑھ لیں۔ چند ناموں کے انگریزی معنی دستیاب ہیں۔ آواز کا ترجمہ نہیں ہوتا۔"],
  ["label[for=language]","زبان"],["#cancel","منسوخ کریں"],
  ["#read","نام اور جزو انگریزی میں سنیں"],
  [".catalog summary","۱۴ پاکستانی اور ۹ امریکی ریکارڈ دیکھیں"],
  [".catalog p","ریکارڈ کھولنے سے پہلے پیکٹ کا کوڈ ملائیں۔"],
  ["aside","ایمرجنسی میں فوری طور پر مقامی ایمرجنسی سروس سے رابطہ کریں۔ ذاتی سوالات کے لیے مستند معالج سے رجوع کریں۔"]
].map(([selector,ur])=>{const node=document.querySelector(selector);return [node,ur,node.innerHTML];});
el("locale").onclick=()=>{
  const ur=document.documentElement.lang==="en";
  reset();
  document.documentElement.lang=ur?"ur":"en";
  document.querySelector("main").dir=ur?"rtl":"ltr";
  for(const [node,translation,original] of labels){
    if(ur) node.textContent=translation;
    else node.innerHTML=original;
  }
  term.placeholder=ur?"مثال کے طور پر پیناڈول":"Try Panadol or PK 101138";
  el("locale").textContent=ur?"English":"اردو";
  el("locale").lang=ur?"en":"ur";
};
const scene=el("scene");
const stack=scene.querySelector(".stack");
scene.onpointermove=e=>{
  if(matchMedia("(prefers-reduced-motion: reduce)").matches||e.pointerType==="touch")return;
  const box=scene.getBoundingClientRect();
  const x=(e.clientX-box.left)/box.width, y=(e.clientY-box.top)/box.height;
  stack.style.transform="rotateX("+(28-32*y)+"deg) rotateY("+(-35+48*x)+"deg) rotateZ(9deg)";
};
scene.onpointerleave=()=>stack.style.removeProperty("transform");
