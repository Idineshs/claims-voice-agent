# © Dinesan Salimkumar. All rights reserved for original contributions.
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from api import app
from models import Claim


class MockInsurerTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Claim.__table__.create(engine)
        self.provider = self.enterContext(patch("claims_api.get_engine", return_value=engine))
        self.store = self.enterContext(patch("mock_insurer._receipts", {}))
        self.client = self.enterContext(TestClient(app))
        self.body = dict(claim_ref="CLM-DEMO-002", policy_ref="POL-DEMO-001",
                         review_confirmed=True, request_id=str(uuid4()))
        result = self.client.post("/api/v1/claims", json={"claim_ref": self.body["claim_ref"]})
        self.assertEqual(result.status_code, 201)
        self.draft = result.json()

    def submit(self, **changes):
        return self.client.post("/mock/v1/submissions", json=self.body | changes)

    def test_policy(self):
        self.provider.reset_mock()
        response = self.client.get("/mock/v1/policies/POL-DEMO-001")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"policy_ref": "POL-DEMO-001", "simulated": True})
        self.provider.assert_not_called()

    def test_missing_policy(self):
        self.assertEqual(self.client.get("/mock/v1/policies/UNKNOWN").status_code, 404)
        self.assertEqual(self.submit(policy_ref="UNKNOWN").status_code, 404)
        self.assertFalse(self.store)

    def test_missing_claim(self):
        self.assertEqual(self.submit(claim_ref="UNKNOWN").status_code, 404)
        self.assertFalse(self.store)

    def test_review_required(self):
        for value in (False, "true", 1, None):
            self.assertEqual(self.submit(review_confirmed=value).status_code, 422)
        del self.body["review_confirmed"]
        self.assertEqual(self.submit().status_code, 422)
        self.assertFalse(self.store)

    def test_invalid_request(self):
        self.assertEqual(self.submit(request_id="bad").status_code, 422)
        self.assertEqual(self.submit(extra="private").status_code, 422)
        self.assertFalse(self.store)

    def test_receipt_preserves_draft(self):
        result = self.submit()
        self.assertEqual(result.status_code, 201)
        self.assertTrue(result.json()["simulated"])
        UUID(result.json()["receipt_id"])
        self.assertEqual(self.client.get("/api/v1/claims/CLM-DEMO-002").json(), self.draft)

    def test_retry(self):
        first = self.submit()
        retry = self.submit()
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(first.json(), retry.json())
        self.assertEqual(len(self.store), 1)

    def test_conflicting_retry(self):
        self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(self.submit(claim_ref="OTHER").status_code, 409)
        self.assertEqual(self.submit(policy_ref="OTHER").status_code, 409)

    def test_storage_failure(self):
        self.provider.side_effect = ValueError("private")
        result = self.submit()
        self.assertEqual(result.status_code, 503)
        self.assertNotIn("private", result.text)
        self.assertFalse(self.store)
