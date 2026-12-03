from fastapi import FastAPI, HTTPException, UploadFile, File, Form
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


@app.get("/test/chat")
async def test_chat():
    return {"reply": await nexus.chat("Reply in 5 words.", "Hello, kaise ho?")}


@app.post("/test/vision")
async def test_vision(image: UploadFile = File(...)):
    try:
        data = await image.read()
        return await vision.extract(data, image.content_type or "image/jpeg")
    except Exception as e:
        raise HTTPException(500, f"{type(e).__name__}: {e}")


@app.post("/ask")
async def ask(image: UploadFile = File(...), question: str = Form(...),
              lang: str = Form("hi")):
    try:
        data = await image.read()
        v = await vision.extract(data, image.content_type or "image/jpeg")
        return await answer.answer_question(question, v, lang)
    except Exception as e:
        raise HTTPException(500, f"{type(e).__name__}: {e}")


@app.post("/stt")
async def stt(audio: UploadFile = File(...), lang: str = Form("hi")):
    try:
        data = await audio.read()
        text = await nexus.transcribe(data, lang, audio.filename or "audio.webm")
        return {"text": text}
    except Exception as e:
        raise HTTPException(500, f"{type(e).__name__}: {e}")


@app.post("/tts")
async def tts(text: str = Form(...)):
    try:
        audio = await nexus.speak(text, TTS_VOICE)
        return Response(content=audio, media_type="audio/mpeg")
    except Exception as e:
        raise HTTPException(500, f"{type(e).__name__}: {e}")


@app.post("/helper/labels")
def add_label(body: LabelIn):
    return {"id": labels.create_label(body.name, body.description, body.keywords)}


@app.get("/helper/labels")
def get_labels():
    return labels.list_labels()


@app.put("/helper/labels/{label_id}")
def edit_label(label_id: int, body: LabelIn):
    if not labels.update_label(label_id, body.name, body.description, body.keywords):
        raise HTTPException(404, "Label nahi mila")
    return {"ok": True}


@app.delete("/helper/labels/{label_id}")
def remove_label(label_id: int):
    if not labels.delete_label(label_id):
        raise HTTPException(404, "Label nahi mila")
    return {"ok": True}