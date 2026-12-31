"""Public-browser adapter for the original DawaLens retrieval engine. No request leaves the browser."""
import re,json
from urllib.parse import urlsplit
import rag
from safety import emergency,URGENT_TEXT,REFUSE
fields={"code","country","name","ingredient","form","packager","manufacturer","pack","effective","updated","version","revision","source_type","source"}
def source_ok(src):
    try:
        u=urlsplit(src)
        if u.scheme!="https" or u.username or u.password or u.port:return False
        return (u.netloc=="e.dra.gov.pk" and u.path=="/public/price" and bool(re.fullmatch(r"page=[0-9]+",u.query))) or (u.netloc=="dailymed.nlm.nih.gov" and u.path=="/dailymed/drugInfo.cfm" and bool(re.fullmatch(r"setid=[0-9a-f-]{36}",u.query))) or (u.netloc=="cclpharma.com" and u.path in ("/wp-content/uploads/2021/02/leaflet-Valam-tablets.pdf","/wp-content/uploads/2022/08/leaflet-Valam-H-tablet-range.pdf") and not u.query)
    except (ValueError,TypeError):return False
def safe_record(x):
    if not isinstance(x,dict) or not source_ok(x.get("source")):return None
    return {k:v for k,v in x.items() if k in fields and isinstance(v,(str,int)) and len(str(v))<=500}
def query(text):
    if not isinstance(text,str) or not 1<=len(text)<=120:return {"status":"ESCALATE","category":"UNSUPPORTED","answer":REFUSE}
    d=rag.lookup(text)
    if d.get("category")=="EMERGENCY":return {"status":"ESCALATE","category":"EMERGENCY","answer":URGENT_TEXT}
    if d.get("category")=="IDENTITY":
        item=safe_record(d.get("label"))
        if item:
            return {"status":"ANSWERED","category":"IDENTITY","label":item,"answer":f"Recorded source metadata · {item.get('code','')} · {item.get('name','')} · {item.get('ingredient','')} · {item.get('form','')}. Not verification of a physical pack, current registration or suitability."}
    if d.get("category")=="NAME_ONLY":
        seen=set();records=[];listings=[]
        for ns in ("records","listings"):
            for item in d.get(ns,[])[:100]:
                item=safe_record(item)
                if not item:continue
                key=(item.get("code"),item.get("name"),item.get("form"),item.get("source"))
                if key in seen:continue
                seen.add(key)
                if len(seen)>30:break
                (records if ns=="records" else listings).append(item)
        if records or listings:
            return {"status":"CLARIFY","category":"NAME_ONLY","records":records,"listings":listings,"english_term":d.get("english_term"),"answer":"Catalogue candidates only. Compare the full recorded name, market, manufacturer, printed code and formulation. These records do not establish identity or give clinical advice."}
    return {"status":"ESCALATE","category":d.get("category") if d.get("category") in ("INDEX_ONLY","UNSUPPORTED") else "UNSUPPORTED","answer":REFUSE}
def status():
    return {"titles":list(rag.CCL)+rag.catalogue_titles(),"library":[{"code":p["code"],"name":p["name"]} for p in rag.PK_RECORDS+rag.LABELS],"translation":False}
def review_transcript(text):
    if emergency(text):return {"text":"","alert":URGENT_TEXT}
    term=rag.translate_name(text)
    return {"text":text[:120],"english_term":term}
