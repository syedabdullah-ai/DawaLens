"""Offline speech. No model-name lookup or automatic downloads."""
from pathlib import Path
import sys, shutil, subprocess, threading, tempfile, wave, io
from functools import lru_cache
from contextlib import contextmanager

MODEL = Path(__file__).parent / "voices/en_US-lessac-medium.onnx"
PIPER = Path(sys.executable).with_name("piper.exe")
CACHE = Path.home() / ".cache/whisper"
lock = threading.Lock()

def available():
    return {"speak": PIPER.is_file() and MODEL.is_file() and Path(str(MODEL)+".json").is_file(),
            "transcribe": bool(shutil.which("ffmpeg") and any((CACHE/f"{n}.pt").is_file() for n in ("small","base")) and
                               __import__("importlib.util", fromlist=["util"]).find_spec("whisper"))}

@contextmanager
def exclusive():
    if not lock.acquire(blocking=False):
        raise BlockingIOError
    try:
        yield
    finally:
        lock.release()

@lru_cache(maxsize=1)
def load():
    import whisper
    for name in ("small", "base"):
        path = CACHE / f"{name}.pt"
        if path.is_file():
            try:
                return name, whisper.load_model(str(path), device="cpu")
            except Exception:
                continue
    raise RuntimeError("No usable cached checkpoint")

def transcribe(data, language):
    with exclusive():
        import numpy as np
        pcm = subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-protocol_whitelist","pipe",
            "-format_whitelist","wav,matroska,webm,ogg,mov,mp4,m4a,3gp,3g2,mj2,mp3",
            "-i","pipe:0","-t","21","-ac","1","-ar","16000","-f","s16le","pipe:1"],
            input=data, capture_output=True, timeout=15, check=True).stdout
        if not pcm or len(pcm)>20*32000:
            raise ValueError
        samples = np.frombuffer(pcm,dtype="<i2").astype("float32")/32768
        result = load()[1].transcribe(samples, task="transcribe", language=None if language=="auto" else language,
            initial_prompt="Transcribe verbatim. Keep separate words in names separated by spaces." if language=="en" else None,
            condition_on_previous_text=False, fp16=False, temperature=0, verbose=None)
        return result["text"].strip()

def speak(text):
    with exclusive(), tempfile.TemporaryDirectory(prefix="dawalens-") as directory:
        path = Path(directory)/"speech.wav"
        subprocess.run([str(PIPER),"--model",str(MODEL),"--output_file",str(path)],
            input=(text+"\n").encode(),capture_output=True,timeout=45,check=True)
        data = path.read_bytes()
        with wave.open(io.BytesIO(data)) as wav:
            if not wav.getnframes():
                raise ValueError
        return data
