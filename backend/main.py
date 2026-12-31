"""DawaLens local educational label browser."""
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException, Response
from fastapi.responses import JSONResponse, FileResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, ConfigDict
import voice
import photo
from rag import lookup, LABELS, PK_RECORDS, catalogue_titles, CCL, translate_name
from safety import emergency, URGENT_TEXT

UI = Path(__file__).resolve().parents[1]/"frontend"
app = FastAPI(title="DawaLens", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(photo.router)
HOSTS = {"127.0.0.1:8000","localhost:8000"}

@app.middleware("http")
async def local_only(request: Request, call_next):
    h = request.headers
    host = h.get("host")
    if host not in HOSTS or h.get("origin", "http://"+host) != "http://"+host or h.get("sec-fetch-site")=="cross-site":
        return Response(status_code=403)
    if request.method=="POST":
        if h.get("x-dawalens")!="local":
            return Response(status_code=403)
        if request.url.path.startswith("/voice/") and h.get("x-voice-consent")!="yes":
            return Response(status_code=403)
        size = h.get("content-length","")
        if not size.isdigit() or len(size)>8 or int(size) > (3240000 if request.url.path=="/photo/read" else 2000000 if request.url.path=="/voice/transcribe" else 4096):
            return Response(status_code=413)
    response = await call_next(request)
    response.headers.update({"Cache-Control":"no-store","Referrer-Policy":"no-referrer",
        "Content-Security-Policy":"default-src 'self'; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        "Permissions-Policy":"microphone=(self), camera=(), geolocation=()","X-Content-Type-Options":"nosniff"})
    return response

@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail":"Enter a short label identifier."},status_code=422)

class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1,max_length=500)

@app.get("/")
def home():
    return FileResponse(UI/"index.html")

@app.get("/status")
def status():
    return dict(**voice.available(), translation=False, translation_scope="urdu_catalogue_names", titles=list(CCL)+catalogue_titles(), name_glossary=True, products=[p["code"] for p in PK_RECORDS + LABELS], library=[{"code":p["code"],"name":p["name"]} for p in PK_RECORDS + LABELS])

@app.post("/ask")
def ask(q: Question):
    return lookup(q.text)

def audio_call(fn,*args):
    try:
        return fn(*args)
    except BlockingIOError:
        raise HTTPException(409,"Voice is busy. Try again shortly.") from None
    except Exception:
        raise HTTPException(503,"Local voice unavailable or invalid recording. Use text instead.") from None

@app.post("/voice/transcribe")
async def transcribe(request: Request):
    if request.headers.get("content-type","").split(";")[0] not in {"audio/webm","audio/wav","audio/mp4","audio/ogg"}:
        raise HTTPException(415,"Unsupported recording format.")
    language = request.headers.get("x-language","auto")
    if language not in {"auto","ur","en"}:
        raise HTTPException(400,"Unsupported language.")
    data = await request.body()
    if not data:
        raise HTTPException(422,"Empty recording.")
    text = await run_in_threadpool(audio_call,voice.transcribe,data,language)
    if not text:
        raise HTTPException(422,"No speech detected.")
    if emergency(text):
        return {"text":text,"alert":URGENT_TEXT}
    english=translate_name(text)
    if english:
        return {"text":text,"english_term":english}
    return {"text":text}

@app.post("/voice/speak")
def speak(q: Question):
    result = lookup(q.text)
    if result["status"]!="ANSWERED":
        raise HTTPException(422,"Only label identities can be played.")
    item = result["label"]
    spoken = f"The product name is {item['name']}. The ingredient listing is {item['ingredient']}. Check the printed code on screen."
    return Response(audio_call(voice.speak,spoken),media_type="audio/wav")

app.mount("/assets",StaticFiles(directory=UI),name="assets")
