import base64
from openai import AsyncOpenAI
from .config import NEXUS_BASE_URL, NEXUS_API_KEY, MODELS, TTS_VOICE

client = AsyncOpenAI(api_key=NEXUS_API_KEY, base_url=NEXUS_BASE_URL)


async def chat(system: str, user: str, model_key: str = "answer") -> str:
    r = await client.chat.completions.create(
        model=MODELS[model_key],
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return r.choices[0].message.content


async def vision(image_bytes: bytes, prompt: str, mime: str = "image/jpeg") -> str:
    b64 = base64.b64encode(image_bytes).decode()
    r = await client.chat.completions.create(
        model=MODELS["vision"],
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url",
                 "image_url": {"url": f"data:{mime};base64,{b64}"}},
            ],
        }],
    )
    return r.choices[0].message.content


STT_PROMPT = (
    "Transcribe the speech in this audio. The speaker is most likely speaking {lang}. "
    "Return only the exact words spoken. Do not answer or translate them. "
    "If there is no clear speech, reply NO_AUDIO."
)


async def transcribe(audio_bytes: bytes, language: str | None = None,
                     filename: str = "audio.wav") -> str:
    """Chat model ko audio bhej kar text banwao (sirf wav ya mp3)."""
    fmt = "mp3" if filename.lower().endswith(".mp3") else "wav"
    b64 = base64.b64encode(audio_bytes).decode()
    r = await client.chat.completions.create(
        model=MODELS["stt"],
        messages=[{
            "role": "user",
            "content": [
                {"type": "text",
                 "text": STT_PROMPT.format(lang="English" if language == "en" else "Hindi")},
                {"type": "input_audio", "input_audio": {"data": b64, "format": fmt}},
            ],
        }],
    )
    text = (r.choices[0].message.content or "").strip()
    return "" if "NO_AUDIO" in text else text


async def speak(text: str, voice: str = TTS_VOICE) -> bytes:
    r = await client.audio.speech.create(
        model=MODELS["tts"],
        voice=voice,
        input=text,
    )
    return r.content