# © Dinesan Salimkumar. All rights reserved for original contributions.
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.pool import StaticPool

from api import app
from models import Base, Message


class MessageTests(unittest.TestCase):
    def setUp(self):
        self.db = create_engine("sqlite://", poolclass=StaticPool,
                                connect_args={"check_same_thread": False})
        self.addCleanup(self.db.dispose)
        with self.db.begin() as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
            Base.metadata.create_all(conn)
        self.provider = self.enterContext(patch("claims_api.get_engine", return_value=self.db))
        self.client = self.enterContext(TestClient(app))
        self.first = self.start("A")

    def start(self, ref):
        path = "/api/v1/claims"
        self.client.post(path, json={"claim_ref": ref})
        return self.client.post(f"{path}/{ref}/calls", json={"request_id": str(uuid4())}).json()

    def post(self, sid=None, **changes):
        sid = sid or self.first["session_id"]
        body = dict(turn_no=1, speaker="caller", language_code="es", original_text="¡Hola!")
        return self.client.post(f"/api/v1/sessions/{sid}/messages", json=body | changes)

    def test_translation(self):
        reply = self.post(english_translation="Hello!")
        self.assertEqual(reply.status_code, 201)
        self.assertEqual(reply.json()["turn_no"], 1)
        with self.db.connect() as conn:
            row = conn.execute(select(Message.__table__)).one()
        self.assertEqual(row.message_id, UUID(reply.json()["message_id"]))
        self.assertEqual((row.original_text, row.english_translation), ("¡Hola!", "Hello!"))

    def test_session_isolation(self):
        other = self.start("B")
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(self.post(other["session_id"], language_code="ml",
                                   original_text="നമസ്കാരം").status_code, 201)
        with self.db.connect() as conn:
            rows = dict(conn.execute(select(Message.session_id, Message.original_text)).all())
        self.assertEqual(rows, {UUID(self.first["session_id"]): "¡Hola!",
                                UUID(other["session_id"]): "നമസ്കാരം"})

    def test_duplicate(self):
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(self.post(original_text="Changed").status_code, 409)
        with self.db.connect() as conn:
            self.assertEqual(conn.scalars(select(Message.original_text)).all(), ["¡Hola!"])

    def test_invalid(self):
        for fields in (dict(turn_no=True), dict(turn_no=0), dict(speaker="other"),
                       dict(original_text=" "), dict(language_code=""), dict(extra="private")):
            reply = self.post(**fields)
            self.assertEqual(reply.status_code, 422)
            self.assertNotIn("private", reply.text)

    def test_missing(self):
        self.assertEqual(self.post(uuid4()).status_code, 404)

    def test_reconnected(self):
        new = self.client.post(f"/api/v1/calls/{self.first['call_id']}/sessions",
                               json={"session_no": 2}).json()
        self.assertEqual(self.post().status_code, 409)
        self.assertEqual(self.post(new["session_id"], speaker="assistant").status_code, 201)

    def test_storage_error(self):
        self.provider.side_effect = ValueError("private")
        reply = self.post()
        self.assertEqual(reply.status_code, 503)
        self.assertNotIn("private", reply.text)
