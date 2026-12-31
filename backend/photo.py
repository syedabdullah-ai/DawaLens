"""Offline Windows OCR from bounded raw grayscale pixels only."""
import subprocess
import threading
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool

router = APIRouter()
busy = threading.Lock()

def recognize(data, width, height):
    if not busy.acquire(blocking=False):
        raise HTTPException(409, "Scanner busy. Try again shortly.")
    try:
        result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
            "-File", str(Path(__file__).with_name("ocr.ps1")), str(width), str(height)],
            input=data, capture_output=True, timeout=22, check=True)
        return result.stdout.decode("utf8").strip()[:3000]
    except (OSError, subprocess.SubprocessError, UnicodeError):
        raise HTTPException(503, "Windows English OCR unavailable. Enter the code manually.") from None
    finally:
        busy.release()

@router.post("/photo/read")
async def scan(request: Request):
    if request.headers.get("x-photo-consent") != "yes":
        raise HTTPException(403, "Photo consent required.")
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415, "Expected grayscale pixels.")
    try:
        w,h = (int(request.headers.get("x-"+k,"")) for k in ("width","height"))
    except ValueError:
        raise HTTPException(422, "Invalid dimensions.") from None
    if not (32<=w<=1800 and 32<=h<=1800):
        raise HTTPException(422, "Invalid dimensions.")
    data = await request.body()
    if len(data)!=w*h:
        raise HTTPException(422, "Invalid pixel count.")
    text = await run_in_threadpool(recognize,data,w,h)
    if not text:
        raise HTTPException(422, "No text detected. Try a sharper photo in even light.")
    return {"text":text}
