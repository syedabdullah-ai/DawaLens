"""Privacy-conscious cloud adapter over DawaLens's existing catalogue."""
from pathlib import Path
import sys, re, io, subprocess, shutil, wave, threading
from urllib.parse import urlsplit
from functools import lru_cache
import hashlib

BACKEND=Path(__file__).resolve().parents[1]/"backend"
sys.path.insert(0,str(BACKEND))
import rag
from safety import emergency, URGENT_TEXT, REFUSE

MAX_PHOTO=5*1024*1024
MAX_AUDIO=2*1024*1024
MODEL_ID="Systran/faster-whisper-base"
MODEL_REV="ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"
_lock=threading.Lock()
FIELDS=("code","country","name","ingredient","form","packager","manufacturer","pack","effective","updated","version","revision","source_type","source")
def approved_source(source):
    if not isinstance(source,str):return False
    try:
        u=urlsplit(source)
        if u.scheme!="https" or u.username or u.password or u.port:return False
    except ValueError:return False
    return (u.netloc=="e.dra.gov.pk" and u.path=="/public/price" and bool(re.fullmatch(r"page=[0-9]+",u.query))) or (u.netloc=="dailymed.nlm.nih.gov" and u.path=="/dailymed/drugInfo.cfm" and bool(re.fullmatch(r"setid=[0-9a-f-]{36}",u.query))) or (u.netloc=="cclpharma.com" and u.path in ("/wp-content/uploads/2021/02/leaflet-Valam-tablets.pdf","/wp-content/uploads/2022/08/leaflet-Valam-H-tablet-range.pdf") and not u.query)
def safe_record(item):
    if not isinstance(item,dict) or not approved_source(item.get("source")):return None
    out={k:v for k,v in item.items() if k in FIELDS and isinstance(v,(str,int)) and len(str(v))<=500}
    return out if out.get("name") else None
def lookup(text):
    if not isinstance(text,str) or not (1<=len(text)<=120):
        return {"status":"unsupported","message":REFUSE,"records":[]}
    if emergency(text):return {"status":"emergency","message":URGENT_TEXT,"records":[]}
    # Use the original retrieval engine; never display generated or clinical summaries,
    # answer strings, inferred uses, dosages, substitutions or legacy text.
    original=rag.lookup(text)
    if original.get("category")=="EMERGENCY":
        return {"status":"emergency","message":URGENT_TEXT,"records":[]}
    if original.get("category")=="IDENTITY":
        record=safe_record(original.get("label"))
        if record:
            return {"status":"identity","message":"Matched a stored label or price-listing code. This does not verify a physical package, current registration, availability or suitability. Check the official source.","records":[record]}
    if original.get("category")=="NAME_ONLY":
        out=[]; seen=set()
        for item in [*original.get("records",[]),*original.get("listings",[])]:
            r=safe_record(item)
            if r:
                key=(r.get("code"),r.get("name"),r.get("form"),r.get("source"))
                if key not in seen:
                    seen.add(key);out.append(r)
        if out:return {"status":"candidates","message":"Catalogue candidates only. Compare the exact printed code, market, manufacturer and formulation. Names do not establish identity.","records":out[:30],"truncated":len(out)>30}
    return {"status":"unsupported","message":REFUSE,"records":[]}
def raw_photo(data):
    if not data or len(data)>MAX_PHOTO:raise ValueError("Image must be ≤5 MB.")
    from PIL import Image, ImageOps
    with Image.open(io.BytesIO(data)) as im:
        if im.format not in ("JPEG","PNG","WEBP") or im.width<32 or im.height<32 or im.width*im.height>8_000_000:
            raise ValueError("Unsupported image format or dimensions.")
        x=ImageOps.exif_transpose(im).convert("L")
        x.thumbnail((1800,1800))
        buf=io.BytesIO();x.save(buf,format="PNG");return buf.getvalue()
def ocr_image(data):
    if not shutil.which("tesseract"):raise RuntimeError("OCR executable unavailable")
    raw=raw_photo(data)
    with _lock:
        p=subprocess.run(["tesseract","stdin","stdout","-l","eng","--psm","6"],input=raw,capture_output=True,timeout=20,check=True)
    return p.stdout.decode("utf8","replace").strip()[:1000]
def validate_audio(data):
    if not data or len(data)>MAX_AUDIO:raise ValueError("Audio must be ≤2 MB.")
    with wave.open(io.BytesIO(data),"rb") as f:
        if f.getcomptype()!="NONE" or f.getnchannels()!=1 or f.getframerate()!=16000 or f.getsampwidth()!=2 or f.getnframes()/f.getframerate()>15.5:
            raise ValueError("Record up to 15 seconds of 16 kHz mono PCM audio.")
    return data
def make_model():
    from faster_whisper import WhisperModel
    return WhisperModel(MODEL_ID,revision=MODEL_REV,device="cpu",compute_type="int8",cpu_threads=1,num_workers=1)
def transcribe(data,model,language):
    validate_audio(data)
    if language not in ("auto","ur","en"):raise ValueError("Unsupported language")
    # Streamlit records 16kHz mono PCM; use the supported ndarray input so PyAV is not needed.
    import numpy as np
    with wave.open(io.BytesIO(data),"rb") as f:
        samples=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype("float32")/32768.0
    if not samples.size:raise ValueError("Empty recording")
    with _lock:
        segments,_=model.transcribe(samples,language=None if language=="auto" else language,task="transcribe",beam_size=3,initial_prompt="Transcribe verbatim. Keep distinct words and numbers separate." if language=="en" else None,condition_on_previous_text=False,temperature=0.0,vad_filter=False)
        text=" ".join(s.text.strip() for s in segments).strip()[:500]
    return text
@lru_cache(maxsize=1)
def make_piper():
    from huggingface_hub import hf_hub_download
    try:
        from piper_tts import PiperVoice
    except ImportError:
        from piper import PiperVoice
    voice_path="en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx"
    path=hf_hub_download("rhasspy/piper-voices",voice_path,revision="v1.0.0")
    conf=hf_hub_download("rhasspy/piper-voices",voice_path+".json",revision="v1.0.0")
    # Verify the model file published checksum (no weights are redistributed).
    digest=hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if digest!="6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22":
        raise RuntimeError("Voice model checksum not verified")
    return PiperVoice.load(path,config_path=conf)
def normalize_wave(data):
    r=subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-i","pipe:0","-ac","1","-ar","16000","-f","s16le","pipe:1"],input=data,capture_output=True,timeout=12,check=True)
    if not r.stdout or len(r.stdout)>MAX_AUDIO:raise RuntimeError("Invalid speech")
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(r.stdout)
    return buf.getvalue()
def synthesize_english(text, prefer_neural=True):
    if not isinstance(text,str) or not 1<=len(text)<=180:raise ValueError("Invalid speech text")
    # Only called with a fixed synthetic fixture or pre-approved stored-label name.
    raw=None; engine="Piper LJSpeech medium"
    with _lock:
        if prefer_neural:
            try:
                buf=io.BytesIO()
                with wave.open(buf,"wb") as w:make_piper().synthesize_wav(text,w)
                raw=buf.getvalue()
            except Exception:raw=None
        if raw is None:
            engine="eSpeak NG fallback"
            if not shutil.which("espeak-ng"):raise RuntimeError("Speech executable unavailable")
            raw=subprocess.run(["espeak-ng","-v","en","-s","140","--stdout",text],capture_output=True,timeout=12,check=True).stdout
    if not raw.startswith(b"RIFF"):raise RuntimeError("Speech unavailable")
    return normalize_wave(raw),engine
def speak_label(record):
    if not safe_record(record) or not record.get("code"):raise ValueError("Exact record required")
    # Only recorded label identity, never the search input or clinical details.
    return synthesize_english("Recorded product name: "+record["name"]+". Compare the printed code and source.")[0]
def clear_allowed():
    return True
