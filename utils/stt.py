# IMPORTS
import json
import os
import urllib.request
import zipfile
import speech_recognition as sr
from vosk import KaldiRecognizer, Model, SetLogLevel
from config import VOSK_MODEL


# Model Config
MODEL_NAME = VOSK_MODEL 
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"
VOICE_DIR = os.path.join(os.path.abspath("."), "voice")
MODEL_PATH = os.path.join(VOICE_DIR, MODEL_NAME)

_model = None


def ensure_model() -> str:
    if os.path.isdir(os.path.join(MODEL_PATH, "am")):
        return MODEL_PATH

    os.makedirs(VOICE_DIR, exist_ok=True)
    zip_path = MODEL_PATH + ".zip"
    print(f"Downloading Vosk model to {VOICE_DIR} ...")

    def progress(block, block_size, total):
        if total > 0:
            pct = min(100, block * block_size * 100 // total)
            print(f"\r  {pct}%", end="", flush=True)

    urllib.request.urlretrieve(MODEL_URL, zip_path, progress)
    print("\nExtracting...")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(VOICE_DIR)
    os.remove(zip_path)
    return MODEL_PATH


def get_model() -> Model:
    global _model
    if _model is None:
        _model = Model(ensure_model())
    return _model


def transcribe(audio: sr.AudioData) -> str:
    rec = KaldiRecognizer(get_model(), 16000)
    rec.AcceptWaveform(audio.get_raw_data(convert_rate=16000, convert_width=2))
    text = json.loads(rec.FinalResult()).get("text", "").strip()
    if not text:
        raise sr.UnknownValueError()
    return text