# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Local demo for short, fictional WAV recordings only."""
import io
import os
import struct
import wave
from pathlib import Path
from time import perf_counter

from dotenv import dotenv_values
from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from groq import Groq, GroqError, RateLimitError, APITimeoutError
from pydantic import BaseModel

MODEL = "whisper-large-v3-turbo"
MAX_BYTES = 1_000_000
RATE = 16000


class AudioRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def dispatch(request):
            length = request.headers.get("content-length", "")
            if not length.isdigit() or len(length) > 10 or "transfer-encoding" in request.headers:
                raise HTTPException(411, "Send a file with a known length")
            if int(length) > MAX_BYTES + 16384:
                raise HTTPException(413, "Upload too large")
            try:
                return await handler(request)
            except RequestValidationError:
                raise HTTPException(422, "Check the WAV file and cloud consent") from None

        return dispatch


router = APIRouter(prefix="/api/v1", tags=["Speech"], route_class=AudioRoute)


class Transcript(BaseModel):
    text: str
    language: str
    model: str
    audio_seconds: float
    processing_seconds: float
    human_review_required: bool = True


def prepare_audio(data):
    """Rebuild PCM audio without original filename, metadata or trailing chunks."""
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Upload too large")
    try:
        with wave.open(io.BytesIO(data), "rb") as source:
            if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, RATE):
                raise HTTPException(415, "Use 16 kHz mono 16-bit PCM WAV")
            count = source.getnframes()
            if count > RATE * 30:
                raise HTTPException(413, "Maximum duration is 30 seconds")
            frames = source.readframes(count)
            if not count or len(frames) != count * 2:
                raise HTTPException(422, "Empty or truncated recording")
    except (wave.Error, EOFError, struct.error, ValueError, RuntimeError, OSError):
        raise HTTPException(415, "Invalid PCM WAV") from None
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as target:
        target.setparams((1, 2, RATE, count, "NONE", "not compressed"))
        target.writeframes(frames)
    return buffer.getvalue(), count / RATE


def api_key():
    return os.getenv("GROQ_API_KEY") or dotenv_values(
        Path(__file__).with_name(".env"), interpolate=False
    ).get("GROQ_API_KEY")


@router.post("/transcriptions")
def transcribe(response: Response, file: UploadFile = File(...),
               allow_cloud: bool = Form(False, description="Send fictional audio to Groq")) -> Transcript:
    """Send one synthetic WAV to Groq only with consent. No database writes."""
    response.headers["Cache-Control"] = "no-store"
    try:
        if not allow_cloud:
            raise HTTPException(422, "Confirm cloud processing for fictional audio")
        audio, duration = prepare_audio(file.file.read(MAX_BYTES + 1))
    finally:
        file.file.close()
    key = api_key()
    if not key:
        raise HTTPException(503, "Speech service not configured")
    start = perf_counter()
    try:
        with Groq(api_key=key, max_retries=0, timeout=30) as client:
            result = client.audio.transcriptions.create(
                file=("clip.wav", audio, "audio/wav"), model=MODEL,
                response_format="verbose_json", temperature=0,
            )
    except RateLimitError:
        raise HTTPException(429, "Speech quota or rate limit reached") from None
    except APITimeoutError:
        raise HTTPException(504, "Speech service timed out") from None
    except GroqError:
        raise HTTPException(502, "Speech service failed") from None
    text = (getattr(result, "text", None) or "").strip()
    language = (getattr(result, "language", None) or "").strip()
    if not text or not language:
        raise HTTPException(502, "Incomplete transcription")
    return Transcript(text=text, language=language, model=MODEL,
                      audio_seconds=duration, processing_seconds=round(perf_counter()-start, 3))
