# © Dinesan Salimkumar. All rights reserved for original contributions.
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from api import app
from models import Base


class HistoryTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.provider = self.enterContext(patch("claims_api.get_engine", return_value=engine))
        self.client = self.enterContext(TestClient(app))
        self.claim = self.create("/claims", claim_ref="A")

    def create(self, path, **body):
        result = self.client.post("/api/v1" + path, json=body)
        self.assertEqual(result.status_code, 201)
        return result.json()

    def history(self, ref="A"):
        return self.client.get(f"/api/v1/claims/{ref}/history")

    def start(self, ref="A"):
        return self.create(f"/claims/{ref}/calls", request_id=str(uuid4()))

    def say(self, session, turn, text, translation=None):
        return self.create(f"/sessions/{session['session_id']}/messages",
                           turn_no=turn, speaker="caller", language_code="es",
                           original_text=text, english_translation=translation)

    def test_empty_claim(self):
        response = self.history()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.claim | {"calls": []})
        self.assertEqual(response.headers["cache-control"], "no-store")

    def test_reconnection_and_order(self):
        first = self.start()
        second = self.create(f"/calls/{first['call_id']}/sessions", session_no=2)
        self.say(second, 2, "Estoy bien.")
        receipt = self.say(second, 1, "¡Hola!", "Hello!")
        calls = self.history().json()["calls"]
        self.assertEqual(len(calls), 1)
        self.assertNotIn("request_id", calls[0])
        sessions = calls[0]["sessions"]
        self.assertEqual([s["session_no"] for s in sessions], [1, 2])
        self.assertEqual(sessions[0]["messages"], [])
        self.assertIsNotNone(sessions[0]["disconnected_at"])
        messages = sessions[1]["messages"]
        self.assertEqual([m["turn_no"] for m in messages], [1, 2])
        self.assertEqual(messages[0]["message_id"], receipt["message_id"])
        self.assertEqual(messages[0]["original_text"], "¡Hola!")
        self.assertEqual(messages[0]["english_translation"], "Hello!")
        self.assertIsNone(messages[1]["english_translation"])

    def test_two_calls(self):
        calls = [self.start(), self.start()]
        result = self.history().json()["calls"]
        self.assertCountEqual([c["call_id"] for c in result], [c["call_id"] for c in calls])
        keys = [(c["started_at"], c["call_id"]) for c in result]
        self.assertEqual(keys, sorted(keys))

    def test_claim_isolation(self):
        self.create("/claims", claim_ref="B")
        self.say(self.start("A"), 1, "Mensaje uno")
        self.say(self.start("B"), 1, "Mensaje dos")
        for ref, expected in [("A", "Mensaje uno"), ("B", "Mensaje dos")]:
            calls = self.history(ref).json()["calls"]
            texts = [m["original_text"] for c in calls for s in c["sessions"]
                     for m in s["messages"]]
            self.assertEqual(texts, [expected])

    def test_missing(self):
        self.assertEqual(self.history("missing").status_code, 404)

    def test_blank(self):
        self.assertEqual(self.history("%20").status_code, 422)

    def test_unavailable(self):
        self.provider.side_effect = ValueError("private")
        result = self.history()
        self.assertEqual(result.status_code, 503)
        self.assertNotIn("private", result.text)
