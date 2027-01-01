# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Local demonstration with fictional reports only."""
from datetime import datetime
from functools import lru_cache
from uuid import UUID

from fastapi import APIRouter, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from database import build_engine
from models import Claim


class SafeRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def dispatch(request):
            try:
                return await handler(request)
            except RequestValidationError:
                raise HTTPException(422, "Invalid claim request") from None

        return dispatch


router = APIRouter(prefix="/api/v1", tags=["Claims"], route_class=SafeRoute)


class DraftInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    claim_ref: str = Field(min_length=1, pattern=r"^[^\x00]+$", examples=["CLM-DEMO-002"])


class DraftOutput(BaseModel):
    claim_id: UUID
    claim_ref: str
    status: str
    created_at: datetime


@lru_cache(maxsize=1)
def get_engine():
    return build_engine()


@router.post("/claims", status_code=201, responses={
    409: {"description": "Claim reference already exists"},
    503: {"description": "Storage unavailable"},
})
def create_draft(body: DraftInput) -> DraftOutput:
    """Create a fictional draft without filing an insurance claim."""
    statement = (
        insert(Claim)
        .values(claim_ref=body.claim_ref)
        .on_conflict_do_nothing(index_elements=["claim_ref"])
        .returning(Claim.claim_id, Claim.claim_ref, Claim.status, Claim.created_at)
    )
    try:
        with get_engine().begin() as connection:
            row = connection.execute(statement).mappings().one_or_none()
            if row is None:
                raise HTTPException(409, "Claim reference already exists")
            return DraftOutput.model_validate(dict(row))
    except (SQLAlchemyError, ValueError, OSError):
        raise HTTPException(503, "Storage unavailable") from None
