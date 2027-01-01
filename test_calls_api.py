# © Dinesan Salimkumar. All rights reserved for original contributions.
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.pool import StaticPool

from api import app
from models import Base, Call, CallSession, Claim


class CallTests(unittest.TestCase):
    def setUp(self):
        self.db = create_engine("sqlite://", poolclass=StaticPool,
                                connect_args={"check_same_thread": False})
        self.addCleanup(self.db.dispose)
        with self.db.begin() as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
            Base.metadata.create_all(conn)
            conn.execute(Claim.__table__.insert(), [{"claim_ref": "A"}, {"claim_ref": "B"}])
        self.enterContext(patch("claims_api.get_engine", return_value=self.db))
        self.client = self.enterContext(TestClient(app))
        self.key = str(uuid4())

    def start(self, ref="A", **fields):
        return self.client.post(f"/api/v1/claims/{ref}/calls",
                                json={"request_id": self.key, **fields})

    def test_two_calls_same_claim(self):
        first = self.start()
        second = self.start(request_id=str(uuid4()))
        for result in (first, second):
            self.assertEqual(result.status_code, 201)
            self.assertEqual(result.json()["session_no"], 1)
        for field in ("call_id", "session_id"):
            self.assertNotEqual(first.json()[field], second.json()[field])

    def test_retry_after_reconnection(self):
        first = self.start().json()
        with self.db.begin() as conn:
            conn.execute(CallSession.__table__.insert().values(
                call_id=UUID(first["call_id"]), session_no=2))
        retry = self.start()
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.json(), first)

    def test_other_claim_conflict(self):
        self.assertEqual(self.start().status_code, 201)
        self.assertEqual(self.start("B").status_code, 409)

    def test_missing_claim(self):
        self.assertEqual(self.start("MISSING").status_code, 404)

    def test_invalid_request(self):
        self.assertEqual(self.start(request_id="invalid").status_code, 422)
        self.assertEqual(self.start(session_no=2).status_code, 422)

    def test_session_failure_rolls_back_call(self):
        with self.db.begin() as conn:
            conn.exec_driver_sql("""CREATE TRIGGER fail_session BEFORE INSERT ON call_sessions
                                    BEGIN SELECT RAISE(ABORT, 'private'); END""")
        result = self.start()
        self.assertEqual(result.status_code, 503)
        self.assertNotIn("private", result.text)
        with self.db.connect() as conn:
            self.assertIsNone(conn.scalar(select(Call.call_id)))
