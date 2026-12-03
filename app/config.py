import os
from dotenv import load_dotenv
load_dotenv()

NEXUS_BASE_URL = os.environ["NEXUS_BASE_URL"]
NEXUS_API_KEY = os.environ["NEXUS_API_KEY"]

MODELS = {
    "stt": "whisper-1",
    "vision": "claude-haiku-5-5",
    "answer": "claude-haiku-5-5",
    "validator": "gpt-5-nano",
    "reply": "claude-haiku-5-5",
    "tts": "polly-standard",
}

# Hindi ke liye Polly voice (neural-supported)
TTS_VOICE = "Kajal"
LANG = "hi"