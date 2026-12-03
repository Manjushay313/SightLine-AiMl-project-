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


async def transcribe(audio_bytes: bytes, language: str | None = None,
                     filename: str = "audio.webm") -> str:
    r = await client.audio.transcriptions.create(
        model=MODELS["stt"],
        file=(filename, audio_bytes),
        language=language,  # "hi", "ta" ya "en"
    )
    return r.text


async def speak(text: str, voice: str = TTS_VOICE) -> bytes:
    r = await client.audio.speech.create(
        model=MODELS["tts"],
        voice=voice,
        input=text,
    )
    return r.content