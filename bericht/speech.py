"""onerahmet/openai-whisper-asr-webservice und thorstenvoice/kokoro-tts."""
from secrets import token_hex
from .dialog import Invalid, clean, ServiceError
from .local import request, parse, encode

AUDIO = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "mp4", "audio/wav": "wav"}


def transcribe(cfg, audio, mime):
    if not cfg:
        raise Invalid("Spracherkennung ist noch nicht eingerichtet.")
    if mime not in AUDIO or not audio:
        raise Invalid("Ungültiges Aufnahmeformat.")
    boundary = token_hex(24)
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="audio_file"; filename="aufnahme.{AUDIO[mime]}"\r\nContent-Type: {mime}\r\n\r\n'.encode(),
                  audio, f"\r\n--{boundary}--\r\n".encode()]
    raw, _ = request(cfg, "/asr?task=transcribe&language=de&encode=true&output=json", b"".join(parts),
                     f"multipart/form-data; boundary={boundary}", "Spracherkennung")
    response = parse(raw, "Spracherkennung")
    if not isinstance(response, dict) or not clean(response.get("text", ""), 6000):
        raise ServiceError("Keine Sprache erkannt. Bitte erneut aufnehmen.")
    return response["text"].strip()


def synthesize(cfg, text):
    if not cfg:
        raise Invalid("Sprachausgabe ist noch nicht eingerichtet.")
    text = clean(text, 1200)
    if not text:
        raise Invalid("Kein Text zum Vorlesen.")
    body = {"text": text, "speed": cfg.get("speed", 1.0)}
    raw, mime = request(cfg, "/tts", encode(body), "application/json", "Sprachausgabe", 16_000_000)
    if raw.startswith(b"RIFF") and raw[8:12] == b"WAVE":
        mime = "audio/wav"
    if mime not in ("audio/wav", "audio/x-wav", "audio/mpeg", "audio/ogg", "audio/mp4"):
        raise ServiceError("Sprachausgabe: Audioformat nicht unterstützt.")
    return mime, raw
