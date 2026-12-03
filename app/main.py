import logging
import os
import secrets
import time
from collections import deque

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Header, Depends
from fastapi.responses import Response, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path
from . import nexus, labels, vision, answer
from .config import TTS_VOICE

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="SIGHTLINE")
labels.init_db()
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


MAX_UPLOAD = 5 * 1024 * 1024  # 5 MB
LIMIT_PER_MINUTE = 30
_hits: deque = deque()
log = logging.getLogger("sightline")


def rate_limit():
    """Poore server par per-minute limit, taaki public link se credits na udein."""
    now = time.time()
    while _hits and now - _hits[0] > 60:
        _hits.popleft()
    if len(_hits) >= LIMIT_PER_MINUTE:
        raise HTTPException(429, "Bahut zyada requests. Ek minute baad try karein.")
    _hits.append(now)


def require_pin(x_helper_pin: str = Header("")):
    pin = os.environ.get("HELPER_PIN", "")
    if not pin:
        raise HTTPException(503, "HELPER_PIN set nahi hai")
    if not secrets.compare_digest(x_helper_pin.encode(), pin.encode()):
        rate_limit()  # galat PIN baar baar try karne par rok
        raise HTTPException(401, "Galat PIN")


async def read_limited(f: UploadFile) -> bytes:
    data = await f.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "File bahut badi hai (max 5 MB)")
    return data


def server_error():
    log.exception("request failed")
    return HTTPException(500, "Kuch gadbad hui, dobara try karein.")


class LabelIn(BaseModel):
    name: str
    description: str
    keywords: str = ""


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/ask", dependencies=[Depends(rate_limit)])
async def ask(image: UploadFile = File(...), question: str = Form(...),
              lang: str = Form("hi")):
    try:
        data = await read_limited(image)
        v = await vision.extract(data, image.content_type or "image/jpeg")
        return await answer.answer_question(question, v, lang)
    except HTTPException:
        raise
    except Exception:
        raise server_error()


@app.post("/stt", dependencies=[Depends(rate_limit)])
async def stt(audio: UploadFile = File(...), lang: str = Form("hi")):
    try:
        data = await read_limited(audio)
        text = await nexus.transcribe(data, lang, audio.filename or "audio.webm")
        return {"text": text}
    except HTTPException:
        raise
    except Exception:
        raise server_error()


@app.post("/tts", dependencies=[Depends(rate_limit)])
async def tts(text: str = Form(..., max_length=600)):
    try:
        audio = await nexus.speak(text, TTS_VOICE)
        return Response(content=audio, media_type="audio/mpeg")
    except HTTPException:
        raise
    except Exception:
        raise server_error()


@app.post("/helper/labels", dependencies=[Depends(require_pin)])
def add_label(body: LabelIn):
    return {"id": labels.create_label(body.name, body.description, body.keywords)}


@app.get("/helper/labels", dependencies=[Depends(require_pin)])
def get_labels():
    return labels.list_labels()


@app.put("/helper/labels/{label_id}", dependencies=[Depends(require_pin)])
def edit_label(label_id: int, body: LabelIn):
    if not labels.update_label(label_id, body.name, body.description, body.keywords):
        raise HTTPException(404, "Label nahi mila")
    return {"ok": True}


@app.delete("/helper/labels/{label_id}", dependencies=[Depends(require_pin)])
def remove_label(label_id: int):
    if not labels.delete_label(label_id):
        raise HTTPException(404, "Label nahi mila")
    return {"ok": True}