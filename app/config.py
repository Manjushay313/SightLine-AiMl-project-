import os
from dotenv import load_dotenv
load_dotenv()

NEXUS_BASE_URL = os.environ["NEXUS_BASE_URL"]
NEXUS_API_KEY = os.environ["NEXUS_API_KEY"]

MODELS = {
    "stt": "gemma-4-e2b",
    "vision": "gemma-4-e2b",
    "answer": "nova-micro",
    "validator": "gpt-5-nano",
    "reply": "nova-micro",
    "tts": "polly-standard",
}

# Hindi ke liye Polly voice (standard engine)
TTS_VOICE = "Aditi"
LANG = "hi"