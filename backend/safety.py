"""Routing only. A missed emergency never enables free-form answering."""
import re
import unicodedata

def normalize(text):
    return " ".join(unicodedata.normalize("NFKC",text).casefold().split())

URGENT = re.compile(
    r"emergency|urgent|overdos|too (?:many|much)|poison|swallowed|suicid|kill myself|self.harm|"
    r"chest|heart attack|stroke|bleed|unconscious|passed out|won.t wake|not waking|seizure|"
    r"breath|breathe|chok|gasp|anaphyla|throat.{0,20}(?:swell|clos)|swollen tongue|"
    r"seen[ae]|sinay|seeny|sa+n[sz]|dam ghut|behosh|khoon|zeh[ae]r|zyada.{0,20}(?:kha|le)|"
    r"سانس|سینے|بے\s*ہوش|خون|زہر|فالج|دورہ|خودکشی|ایمرجنسی|زیادہ.{0,20}گول|"
    r"सांस|साँस|सीने|बेहोश|ज़हर|आपात|no puedo respirar|dolor de pecho|لا أستطيع التنفس")

def emergency(text):
    cleaned = "".join(c for c in normalize(text) if unicodedata.category(c) not in ("Cf","Mn"))
    return bool(URGENT.search(normalize(text)) or URGENT.search(cleaned) or "overdose" in re.sub(r"\W","",cleaned))

URGENT_TEXT = ("Possible emergency. Contact local emergency services now. Do not wait for this app. "
               "Foran local emergency service se rabta karein. فوری طور پر مقامی ایمرجنسی سروس سے رابطہ کریں۔")
REFUSE = ("I can only look up exact label records. For personal or medical questions, contact a licensed professional. "
          "Please do not share health details. If urgent, contact local emergency services now.")
