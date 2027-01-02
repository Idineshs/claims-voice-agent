# © Dinesan Salimkumar. All rights reserved for original contributions.
import io
import unittest
import wave
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException, Response, UploadFile
from fastapi.testclient import TestClient
from groq import GroqError

from api import app
from speech_api import transcribe


def wav(rate=16000, frames=16000):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as clip:
        clip.setparams((1, 2, rate, frames, "NONE", "not compressed"))
        clip.writeframes(bytes(2 * frames))
    return buffer.getvalue()


class SpeechAPITests(unittest.TestCase):
    def setUp(self):
        self.key = self.enterContext(patch("speech_api.api_key", return_value="fake"))
        self.groq = self.enterContext(patch("speech_api.Groq"))
        self.create = self.groq.return_value.__enter__.return_value.audio.transcriptions.create
        self.create.return_value = SimpleNamespace(text=" ¡Hola! ", language="Spanish")
        self.client = self.enterContext(TestClient(app))

    def send(self, audio, consent="true"):
        return self.client.post("/api/v1/transcriptions", data={"allow_cloud": consent},
                                files={"file": ("private.wav", audio, "audio/wav")})

    def test_transcript(self):
        r = self.send(wav() + b"private")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["text"], "¡Hola!")
        self.assertEqual(r.json()["language"], "Spanish")
        self.assertEqual(r.json()["audio_seconds"], 1)
        self.assertTrue(r.json()["human_review_required"])
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(self.create.call_args.kwargs["file"], ("clip.wav", wav(), "audio/wav"))

    def test_consent(self):
        r = self.client.post("/api/v1/transcriptions", files={"file": ("a.wav", wav())})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(self.send(wav(), "false").status_code, 422)
        self.groq.assert_not_called()

    def test_bad_format(self):
        for data in (b"fake", wav(8000)):
            self.assertEqual(self.send(data).status_code, 415)
        self.groq.assert_not_called()

    def test_truncated(self):
        self.assertEqual(self.send(wav()[:-10]).status_code, 422)
        self.groq.assert_not_called()

    def test_limits(self):
        for data in (wav(frames=480001), bytes(1100000)):
            self.assertEqual(self.send(data).status_code, 413)
        self.groq.assert_not_called()

    def test_missing_key(self):
        self.key.return_value = None
        self.assertEqual(self.send(wav()).status_code, 503)
        self.groq.assert_not_called()

    def test_failure(self):
        self.create.side_effect = GroqError("private")
        result = self.send(wav())
        self.assertEqual(result.status_code, 502)
        self.assertNotIn("private", result.text)

    def test_cleanup(self):
        for data in (wav(), b"bad"):
            stream = io.BytesIO(data)
            try:
                transcribe(Response(), UploadFile(stream), True)
            except HTTPException:
                self.assertEqual(data, b"bad")
            self.assertTrue(stream.closed)
