"""Static label identity snapshots. The legacy corpus is a name index only."""
from functools import lru_cache
from pathlib import Path
import json
import re
from safety import normalize, emergency, URGENT_TEXT, REFUSE

def label(code, name, ingredient, form, packager, date, version, setid):
    return dict(code=code, country="US", name=name, ingredient=ingredient, form=form,
                packager=packager, updated=date, version=version,
                source="https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="+setid)

LABELS = [
    label("50580-449","Tylenol Extra Strength","Acetaminophen","500 mg film-coated tablet",
          "Kenvue Brands LLC","2026-06-15",24,"59773893-09a8-47a2-943a-e9ea9da4458a"),
    label("50580-937","Tylenol Extra Strength","Acetaminophen","500 mg film-coated tablet",
          "Kenvue Brands LLC","2026-07-22",16,"103d109d-f520-409c-8da2-eb6b0fbec891"),
    label("85237-1786","Advil","Ibuprofen","200 mg coated tablet",
          "Select Consumer Group","2026-07-03",2,"3ca752d8-957c-21b4-e063-6294a90a5285"),
    label("51316-601","Aspirin 81 mg Low Dose","Aspirin","81 mg delayed-release tablet",
          "CVS Woonsocket Prescription Center, Incorporated","2026-04-23",6,"23b29044-6389-42ea-839a-5351557a6ce3"),
    label("70677-1240","Loratadine","Loratadine","10 mg tablet",
          "Strategic Sourcing Services, LLC","2026-01-29",4,"a527f83a-4ae9-47b1-94e0-7ab3148b025f"),
    label("51655-801","Cetirizine Hydrochloride","Cetirizine hydrochloride","10 mg film-coated tablet",
          "Northwind Health Company, LLC","2026-01-01",5,"f70886af-a8a4-63a0-e053-6294a90a2d2c"),
    label("57483-235","Omeprazole","Omeprazole magnesium","20 mg omeprazole equivalent, delayed-release capsule",
          "Innovus Pharmaceuticals, Inc.","2026-12-09",1,"e7ccf584-acc2-49f4-9e0e-f35eebeb1fb1"),
    label("68999-112","Amoxicillin","Amoxicillin","500 mg capsule (anhydrous basis)",
          "Chartwell Governmental & Specialty RX, LLC","2026-10-07",1,"61a9829b-4792-4caa-b75a-b84812f28d4a"),
    label("68788-8600","Metformin Hydrochloride","Metformin hydrochloride","1000 mg film-coated tablet",
          "Preferred Pharmaceuticals Inc.","2025-08-06",2,"e1ebb146-acfd-4301-a79c-f5bb243f8575"),
]
# DRAP prices page 516. The date is the pricing effective date, not label revision.
def pk(reg, brand, manufacturer, date, ingredient="Paracetamol", form="500 mg tablet"):
    return dict(code="PK "+reg, country="PK", name=brand, ingredient=ingredient,
                form=form, manufacturer=manufacturer, pack="200 units", effective=date,
                source="https://e.dra.gov.pk/public/price?page=516")

PK_RECORDS=[
    pk("101138","Panadol","Haleon Pakistan Limited","2026-07-23"),
    pk("001612","Calpol","GlaxoSmithKline Pakistan Limited","2026-07-23"),
    pk("001657","Disprol","Reckitt Benckiser Pakistan Limited","2026-07-23"),
    pk("014891","Pyrol","Semos Pharmaceuticals Pvt Ltd","2026-09-28"),
    pk("019768","Tylol","Don Valley","2026-07-27"),
    pk("022531","Febridol","Lucky Core Industries Limited","2026-07-22"),
    pk("004202","Panaram","Efroze Chemical Industries Pvt. Ltd.","2026-08-18"),
    pk("034307","Fevadol","Pharmatec Pakistan (Pvt.) Limited","2026-07-27"),
    pk("003216","Advimol","Medicaids Pakistan Pvt Ltd","2026-07-27"),
    pk("095999","Barigyl","Barrett Hodgson Pakistan (Pvt.) Ltd","2026-07-27","Metronidazole","400 mg film-coated tablet"),
    pk("095998","Barigyl","Barrett Hodgson Pakistan (Pvt.) Ltd","2026-07-27","Metronidazole","200 mg film-coated tablet"),
    pk("069333","Danizol","Don Valley","2026-07-27","Metronidazole","200 mg tablet"),
    pk("000177","Maxolon","GlaxoSmithKline Pakistan Limited","2026-07-23","Metoclopramide hydrochloride","10 mg tablet"),
    pk("003068","Bactrim","Martin Dow Limited","2026-07-22","Sulphamethoxazole + Trimethoprim","400 mg + 80 mg tablet"),
]
PK_ALIASES={"ڈسپرول":"disprol","میکسولون":"maxolon","میٹرونڈازول":"metronidazole","پیناڈول":"panadol","پینا ڈول":"panadol","کیلپول":"calpol","پیراسیٹامول":"paracetamol","پیرا سیٹامول":"paracetamol"}
# Ingredient search only. See FDA terminology link in README.
ALIASES = {"metformin":"metformin hydrochloride","cetirizine":"cetirizine hydrochloride","paracetamol":"acetaminophen","پیراسیٹامول":"acetaminophen",
           "پیرا سیٹامول":"acetaminophen","آئیبوپروفین":"ibuprofen"}


def build_index():
    import re
    names = set()
    for path in (Path(__file__).resolve().parents[1]/"knowledge/medicines").glob("*.md"):
        names.add(normalize(path.stem.replace("_"," ")))
        try:
            with path.open(encoding="utf-8-sig") as f:
                header = f.read(1024).split("##")[0]
        except (OSError, UnicodeError):
            continue
        for field in re.findall(r"^\*\*(?:Generic Name|Brand Names):\*\* (.+)$",header,re.M):
            # Never split a combination into assumed single-ingredient aliases.
            names.add(normalize(field))
    return names

@lru_cache(maxsize=1)
def legacy_names():
    try:
        return frozenset(json.loads(Path(__file__).with_name("legacy_names.json").read_text("utf8")))
    except (OSError, ValueError):
        return frozenset()

# Only complete catalogue-style questions. Never extract a drug from arbitrary advice requests.
# Manufacturer leaflets, separate from registration and pricing data.
CCL = {
    "Valam": ("5/80","5/160","10/160"),
    "Valam-H": ("5/160/12.5","5/160/25","10/160/12.5","10/160/25"),
    "Valam-H Plus": ("10/320/25",),
}

def manufacturer_matches(key):
    key = re.sub(r"\s*/\s*", "/", key)
    key = re.sub(r"^valam[ ‐‑–-]+h\b","valam-h",key)
    key = re.sub(r"^(?:ویلم|ويلم|ویلام|वैलम)(?= |$)", "valam", key)
    for brand, variants in CCL.items():
        base=normalize(brand)
        plain=brand=="Valam"
        products=[]
        for strength in variants:
            names=[base,base+" tablet",base+" tablets"]
            exact={f"{n} {strength}{unit}" for n in names for unit in ("","mg"," mg"," tablet"," mg tablet")}
            if key not in names and key not in exact:
                continue
            products.append(dict(name=brand,country="PK",manufacturer="CCL Pharmaceuticals",
                ingredient="Amlodipine + Valsartan"+("" if plain else " + Hydrochlorothiazide"),
                form=strength+" mg · film-coated tablet",pack="2 × 7" if plain else "4 × 7",
                source="https://cclpharma.com/wp-content/uploads/"+("2021/02/leaflet-Valam-tablets.pdf" if plain else "2022/08/leaflet-Valam-H-tablet-range.pdf"),
                revision=None,source_type="manufacturer"))
        if products:
            return products
    return []

def name_request(key):
    for pattern in (
        r"(?:tell me about|details (?:of|for)|show details for|what is) (.+)",
        r"(.+?) (?:details|ki details|(?:medicine )?ke (?:bare|baare) (?:mein|me|main) (?:mujhe )?(?:batao|batayein))",
        r"(.+?) کے بارے میں",
        r"(.+?) (?:میڈیسن )?کے بارے میں (?:مجھے )?(?:بتاؤ|بتاو|بتائیں|بتا ہوں)",
        r"(.+?) (?:मेडिसिन )?के बारे में (?:मुझे )?(?:बताओ|बताएं|बताइए)",
    ):
        m=re.fullmatch(pattern,key.rstrip("?؟।."))
        if m:return m[1]
    return key.rstrip("?؟।.")

def listing_keys(title):
    name=normalize(title).rstrip(".")
    yield name
    # Drop the catalogue form suffix only for browsing. Preserve brand qualifiers.
    base=re.split(r"\s+(?:tablets?|tabs?|capsules?|caps?|syrup|suspension|injection|cream|ointment|drops|gel|solution|lotion|sachets?|inhaler|powder|softgel|film coated tablets?|\d+(?:\.\d+)?\s*(?:mg|mcg|ml|gm|g)\b)\b",name,1)[0]
    if len(base)>=3 and base!=name:
        yield base

@lru_cache(maxsize=1)
def directory():
    index={}
    try:
        rows=json.loads(Path(__file__).with_name("drap_index.json").read_text("utf8"))
    except (OSError, ValueError):
        return index
    for item in rows:
        if not re.fullmatch(r"https://e\.dra\.gov\.pk/public/price[?]page=[0-9]+",item["source"]):
            continue
        for key in {*listing_keys(item["name"]),normalize(item["code"])}:
            index.setdefault(key,[]).append(item)
    return index

def catalogue_titles():
    return sorted({p["name"] for k,rows in directory().items() if k.startswith("pk ") for p in rows})

# Only translate reviewed name phrases. Never turn a symptom or a qualifier
# into a product match by dropping words from the transcript.
URDU_NAMES = {
    **PK_ALIASES, "ویلم":"valam", "ويلم":"valam", "ویلام":"valam",
    "ویلم ایچ":"valam-h", "ویلم ایچ پلس":"valam-h plus",
    "اسپرین":"aspirin", "ایسپرین":"aspirin", "آئیبوپروفین":"ibuprofen",
    "میٹفارمن":"metformin", "میٹ فارمن":"metformin", "اموکسی سلین":"amoxicillin",
    "اومیپرازول":"omeprazole", "لوراٹاڈین":"loratadine", "سیٹیریزین":"cetirizine",
}

def translate_name(text):
    if emergency(text):
        return None
    return URDU_NAMES.get(name_request(normalize(text).rstrip("۔")))

def lookup(text):
    if emergency(text):
        return dict(status="ESCALATE", category="EMERGENCY", answer=URGENT_TEXT)
    key = normalize(text)
    for item in PK_RECORDS:
        if key == normalize(item["code"]):
            return dict(status="ANSWERED",category="IDENTITY",label=item,
                        answer=f"Pakistan · {item['code']} · {item['name']} · {item['ingredient']} · {item['form']}.")
    for item in LABELS:
        code = item["code"]
        if key in (code, "us ndc "+code, "ndc "+code):
            return dict(status="ANSWERED",category="IDENTITY",label=item,
                        answer=f"US product NDC {code} · {item['name']} · {item['ingredient']} · {item['form']}.")
    translated = translate_name(key)
    key = translated or name_request(key)
    products=manufacturer_matches(key)
    if products:
        plain=products[0]["name"]=="Valam"
        return dict(status="CLARIFY",category="NAME_ONLY",records=products,matches=[],
                    answer=("CCL lists Valam for high blood pressure. Valam-H contains an additional ingredient. " if plain else "This is a separate three-ingredient formulation. ")+
                           "Compare the full printed name and strength. These numbers describe the tablet, not how much to take.",
                    manufacturer_summary=True,english_term=translated)
    term = ALIASES.get(key,key)
    matches = [p["code"] for p in LABELS if term in (normalize(p["name"]),normalize(p["ingredient"]))]
    pk_term = PK_ALIASES.get(key,key)
    matches.extend(item["code"] for item in PK_RECORDS
                   if pk_term in (normalize(item["name"]),normalize(item["ingredient"]),normalize(item["name"])+" tablets"))
    records=[item for item in PK_RECORDS+LABELS if item["code"] in matches]
    listings=directory().get(pk_term,[])
    if matches or listings:
        gloss = translated
        if not gloss and not key.isascii():
            gloss=ALIASES.get(key)
        return dict(status="CLARIFY",category="NAME_ONLY",matches=matches,english_term=gloss,
                    records=records,listings=listings,
                    answer="Catalogue results only. Compare the full name, strength and code on your pack. These records do not identify your pack or suggest a dose.")
    if key in legacy_names():
        return dict(status="ESCALATE",category="INDEX_ONLY",
                    answer="Name found in the legacy index. No verified product record is available here. "+REFUSE)
    return dict(status="ESCALATE",category="UNSUPPORTED",answer=REFUSE)
