"""Opt-in snapshot builder. Only fixed public catalogue pages, no user input."""
import datetime, html, json, re, time
from pathlib import Path
import requests

def clean(s):
    return " ".join(html.unescape(re.sub("<[^>]*>"," ",s)).split())

def collect():
    session=requests.Session()
    session.trust_env=False
    rows=[]
    for page in [501,510,517,520,530,540,550,560,570,580,590,600,610,620,630,640,650,660,670,680,690,700,710,720,730,740,750,760,770,780]:
        url=f"https://e.dra.gov.pk/public/price?page={page}"
        try:
            r=session.get(url,timeout=12,allow_redirects=False)
            if r.status_code!=200: break
            for row in re.findall(r"<tr\b.*?</tr>",r.content.decode(),re.S):
                cells=re.findall(r"<td\b.*?</td>",row,re.S)
                if len(cells)!=7: continue
                title=re.findall(r'<div class="text-sm font-medium text-gray-900">([^<]+)</div>',cells[0])
                if len(title)!=1: continue
                name=clean(title[0])
                reg,company,_,pack,_,date=map(clean,cells[1:])
                if not re.fullmatch(r"\d{6}",reg) or not company or not pack or not name:continue
                try: effective=datetime.datetime.strptime(date,"%d %b, %Y").date().isoformat()
                except ValueError: continue
                if effective>"2026-12-31":continue
                rows.append(dict(name=name,code="PK "+reg,manufacturer=company,pack=pack,effective=effective,source=url,country="PK"))
            print(page,len(rows),flush=True)
        except requests.RequestException:break
        time.sleep(.6)
    if rows:
        with (Path(__file__).resolve().parents[1]/"backend/drap_index.json").open("x",encoding="utf8") as f:
            json.dump(rows,f,ensure_ascii=False,indent=1)

if __name__=="__main__": collect()
