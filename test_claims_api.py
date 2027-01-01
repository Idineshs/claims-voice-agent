# © Dinesan Salimkumar. All rights reserved for original contributions.
import unittest
from unittest.mock import patch
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.pool import StaticPool

from api import app
from models import Claim


class DraftTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Claim.__table__.create(engine)
        self.engine = engine
        self.provider = self.enterContext(patch("claims_api.get_engine", return_value=engine))
        self.client = self.enterContext(TestClient(app))

    def post(self, **body):
        return self.client.post("/api/v1/claims", json=body)

    def test_create_and_duplicate(self):
        result = self.post(claim_ref=" CLM-DEMO-002 ")
        self.assertEqual(result.status_code, 201)
        draft = result.json()
        self.assertEqual(draft["status"], "draft")
        self.assertEqual(draft["claim_ref"], "CLM-DEMO-002")
        self.assertTrue(draft["created_at"])
        self.assertEqual(self.post(claim_ref="CLM-DEMO-002").status_code, 409)
        with self.engine.connect() as conn:
            self.assertEqual(conn.scalars(select(Claim.claim_id)).all(), [UUID(draft["claim_id"])])

    def test_invalid_input(self):
        for body in [{}, {"claim_ref": "  "}, {"claim_ref": "private", "status": "closed"}]:
            result = self.post(**body)
            self.assertEqual(result.status_code, 422)
            self.assertNotIn("private", result.text)
        self.provider.assert_not_called()

    def test_storage_error(self):
        self.provider.side_effect = ValueError("private")
        result = self.post(claim_ref="CLM-DEMO-002")
        self.assertEqual(result.status_code, 503)
        self.assertNotIn("private", result.text)

    def test_lookup_exact_claim(self):
        self.post(claim_ref="CLM-DEMO-001")
        created = self.post(claim_ref="CLM-DEMO-002")
        self.assertEqual(created.status_code, 201)
        result = self.client.get("/api/v1/claims/CLM-DEMO-002")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), created.json())

    def test_missing_claim(self):
        result = self.client.get("/api/v1/claims/CLM-MISSING")
        self.assertEqual(result.status_code, 404)
        self.assertEqual(result.json(), {"detail": "Claim not found"})

    def test_blank_reference(self):
        self.assertEqual(self.client.get("/api/v1/claims/%20").status_code, 422)
        self.provider.assert_not_called()

    def test_lookup_storage_error(self):
        self.provider.side_effect = ValueError("private")
        result = self.client.get("/api/v1/claims/CLM-DEMO-002")
        self.assertEqual(result.status_code, 503)
        self.assertNotIn("private", result.text)
