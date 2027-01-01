# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Local demonstration with fictional reports only."""
from datetime import datetime
from functools import lru_cache
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from database import build_engine
from models import Call, CallSession, Claim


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


@router.get("/claims/{claim_ref}", responses={
    404: {"description": "Claim not found"},
    503: {"description": "Storage unavailable"},
})
def get_claim(claim_ref: str) -> DraftOutput:
    """Read a fictional claim by reference without changing it."""
    ref = claim_ref.strip()
    if not ref or chr(0) in ref:
        raise HTTPException(422, "Invalid claim request")
    statement = select(
        Claim.claim_id, Claim.claim_ref, Claim.status, Claim.created_at
    ).where(Claim.claim_ref == ref)
    try:
        with get_engine().connect() as connection:
            row = connection.execute(statement).mappings().one_or_none()
    except (SQLAlchemyError, ValueError, OSError):
        raise HTTPException(503, "Storage unavailable") from None
    if row is None:
        raise HTTPException(404, "Claim not found")
    return DraftOutput.model_validate(dict(row))


class CallInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID


class CallStart(BaseModel):
    call_id: UUID
    session_id: UUID
    session_no: int = 1


@router.post("/claims/{claim_ref}/calls", status_code=201, responses={
    200: {"model": CallStart, "description": "Original call and first session"},
    404: {"description": "Claim not found"},
    409: {"description": "Request ID already used for another claim"},
    503: {"description": "Storage unavailable"},
})
def start_call(claim_ref: str, body: CallInput, response: Response) -> CallStart:
    """Use a new UUID per fictional call. Reuse it only to retry that call."""
    ref = claim_ref.strip()
    if not ref or chr(0) in ref:
        raise HTTPException(422, "Invalid claim request")
    try:
        with get_engine().begin() as conn:
            claim_id = conn.scalar(select(Claim.claim_id).where(Claim.claim_ref == ref))
            if claim_id is None:
                raise HTTPException(404, "Claim not found")

            # The unique request_id determines which transaction creates the call.
            call_id = conn.scalar(
                insert(Call).values(claim_id=claim_id, request_id=body.request_id)
                .on_conflict_do_nothing(index_elements=["request_id"])
                .returning(Call.call_id)
            )
            if call_id is not None:
                session_id = conn.scalar(
                    insert(CallSession).values(call_id=call_id, session_no=1)
                    .returning(CallSession.session_id)
                )
            else:
                call_id, owner = conn.execute(
                    select(Call.call_id, Call.claim_id).where(Call.request_id == body.request_id)
                ).one()
                if owner != claim_id:
                    raise HTTPException(409, "Request ID already used for another claim")
                session_id = conn.execute(
                    select(CallSession.session_id).where(
                        CallSession.call_id == call_id, CallSession.session_no == 1
                    )
                ).scalar_one()
                response.status_code = 200
            return CallStart(call_id=call_id, session_id=session_id)
    except (SQLAlchemyError, ValueError, OSError):
        raise HTTPException(503, "Storage unavailable") from None


class ReconnectInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_no: int = Field(strict=True, ge=2, le=2147483647, examples=[2])


@router.post("/calls/{call_id}/sessions", status_code=201, responses={
    200: {"model": CallStart, "description": "Previously recorded session"},
    404: {"description": "Call not found"},
    409: {"description": "Call ended or session out of sequence"},
    503: {"description": "Storage unavailable"},
})
def reconnect(call_id: UUID, body: ReconnectInput, response: Response) -> CallStart:
    """Record a reconnection. Repeat the same session number to retry."""
    number = body.session_no
    try:
        with get_engine().begin() as conn:
            # Serialise reconnect requests for this call on PostgreSQL.
            call = conn.execute(
                select(Call.ended_at).where(Call.call_id == call_id).with_for_update()
            ).one_or_none()
            if call is None:
                raise HTTPException(404, "Call not found")

            sessions = select(CallSession.session_id, CallSession.session_no).where(
                CallSession.call_id == call_id
            )
            existing = conn.scalar(sessions.where(CallSession.session_no == number))
            if existing is not None:
                response.status_code = 200
                return CallStart(call_id=call_id, session_id=existing, session_no=number)
            if call.ended_at is not None:
                raise HTTPException(409, "Call has ended")
            previous = conn.execute(
                sessions.order_by(CallSession.session_no.desc()).limit(1)
            ).one_or_none()
            if previous is None or number != previous.session_no + 1:
                raise HTTPException(409, "Expected the next session number")

            new = conn.execute(
                insert(CallSession).values(call_id=call_id, session_no=number)
                .returning(CallSession.session_id, CallSession.connected_at)
            ).one()
            # If no disconnect was recorded, use the reconnect as the boundary.
            conn.execute(
                update(CallSession).where(
                    CallSession.session_id == previous.session_id,
                    CallSession.disconnected_at.is_(None),
                ).values(disconnected_at=new.connected_at)
            )
            return CallStart(call_id=call_id, session_id=new.session_id, session_no=number)
    except (SQLAlchemyError, ValueError, OSError):
        raise HTTPException(503, "Storage unavailable") from None
