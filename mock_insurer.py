# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Single-process fictional insurer. Restarting the server clears receipts."""
from threading import Lock
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

from claims_api import SafeRoute, get_claim

router = APIRouter(prefix="/mock/v1", tags=["Mock insurer"], route_class=SafeRoute)


class Policy(BaseModel):
    policy_ref: str
    simulated: Literal[True] = True


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)
    claim_ref: str = Field(min_length=1, examples=["CLM-DEMO-002"])
    policy_ref: str = Field(min_length=1, examples=["POL-DEMO-001"])
    request_id: UUID
    review_confirmed: StrictBool = Field(description="Demo review confirmation only")

    @field_validator("review_confirmed")
    @classmethod
    def require_review(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Confirm review before submitting")
        return value


class Receipt(BaseModel):
    receipt_id: UUID
    simulated: Literal[True] = True


_receipts: dict[UUID, tuple[Submission, Receipt]] = {}
_lock = Lock()


@router.get("/policies/{policy_ref}", responses={404: {"description": "Unknown policy"}})
def lookup_policy(policy_ref: str) -> Policy:
    """Look up a fictional reference without determining coverage."""
    if policy_ref != "POL-DEMO-001":
        raise HTTPException(404, "Policy not found")
    return Policy(policy_ref=policy_ref)


@router.post("/submissions", status_code=201, responses={
    200: {"model": Receipt, "description": "Existing simulated receipt"},
    404: {"description": "Unknown policy or claim"},
    409: {"description": "Request ID reused with different data"},
    422: {"description": "Invalid input or missing review confirmation"},
    503: {"description": "Claim storage unavailable"},
})
def simulate_submission(body: Submission, response: Response) -> Receipt:
    """Check both references and issue a temporary receipt. No claim is filed."""
    with _lock:
        previous = _receipts.get(body.request_id)
    if previous is None:
        lookup_policy(body.policy_ref)
        get_claim(body.claim_ref)
        # Keep database access outside the lock and recheck before storing.
        with _lock:
            previous = _receipts.get(body.request_id)
            if previous is None:
                receipt = Receipt(receipt_id=uuid4())
                _receipts[body.request_id] = (body, receipt)
                return receipt
    original, receipt = previous
    if original != body:
        raise HTTPException(409, "Request ID already used for different data")
    response.status_code = 200
    return receipt
