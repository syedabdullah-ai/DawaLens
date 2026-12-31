/* Browser-only fictional data. No medical content or external services. */
(function(root,factory){const d=factory();if(typeof module==='object'&&module.exports)module.exports=d;else root.DawaDemo=d})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
const records=Object.freeze([Object.freeze({code:"DEMO-001",name:"Silver Kite",variant:"Sample A",market:"Fictional PK record",source:"DawaLens synthetic fixture"}),Object.freeze({code:"DEMO-002",name:"Silver Kite",variant:"Sample B",market:"Fictional US record",source:"DawaLens synthetic fixture"}),Object.freeze({code:"DEMO-003",name:"Amber Leaf",variant:"Sample C",market:"Fictional PK record",source:"DawaLens synthetic fixture"})]);
const normalize=s=>String(s??"").normalize("NFKC").trim().toLowerCase().replace(/\s+/g," ");
const aliases=Object.freeze({"سلور کائٹ":"silver kite","ایمبر لیف":"amber leaf"});
function lookup(q){let key=normalize(q);if(key.length>36||!key)return {status:"unsupported",records:[]};key=Object.hasOwn(aliases,key)?aliases[key]:key;const exact=records.find(r=>r.code.toLowerCase()===key);if(exact)return {status:"identity",records:[exact]};const candidates=records.filter(r=>r.name.toLowerCase()===key);return candidates.length?{status:"candidates",records:candidates}:{status:"unsupported",records:[]};}
return {records,lookup};});