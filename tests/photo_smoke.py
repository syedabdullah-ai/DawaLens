"""Synthetic label, in memory only. Run with Python + Pillow on Windows."""
import subprocess, sys
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
im=Image.new("L",(900,360),255)
draw=ImageDraw.Draw(im)
draw.multiline_text((50,40),"SILVER KITE\nFICTIONAL LABEL\nTEST 123456",font=ImageFont.truetype("arial.ttf",60),fill=0,spacing=18)
backend=Path(__file__).resolve().parents[1]/"backend"
subprocess.run([str(backend/"venv/Scripts/python.exe"),"-B","-c", """
from test_local import client
import sys
headers={"content-type":"application/octet-stream","X-Photo-Consent":"yes","X-Width":"900","X-Height":"360"}
r=client.post("/photo/read",content=sys.stdin.buffer.read(),headers=headers)
print(r.status_code,r.json())
assert r.status_code==200 and "SILVER KITE" in r.json()["text"].upper() and "123456" in r.json()["text"]
assert set(r.json())=={"text"}
"""],cwd=Path(__file__).resolve().parent,input=im.tobytes(),check=True)
