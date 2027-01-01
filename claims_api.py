# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Local demonstration with fictional reports only."""
from datetime import datetime
from functools import lru_cache
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from database import build_engine
from models import Call, CallSession, Claim, Message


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


class MessageInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    turn_no: int = Field(strict=True, ge=1, le=2147483647, examples=[1])
    speaker: Literal["caller", "assistant", "handler"]
    language_code: str = Field(examples=["es"])
    original_text: str = Field(examples=["He encontrado un testigo."])
    english_translation: str | None = Field(default=None, examples=["I found a witness."])

    @field_validator("language_code", "original_text", "english_translation")
    @classmethod
    def validate_text(cls, value: str | None) -> str | None:
        if value is not None and (not value.strip() or chr(0) in value):
            raise ValueError("Expected nonblank text")
        return value


class MessageReceipt(BaseModel):
    message_id: UUID
    turn_no: int


@router.post("/sessions/{session_id}/messages", status_code=201, responses={
    404: {"description": "Session not found"},
    409: {"description": "Session closed or turn already recorded"},
    503: {"description": "Storage unavailable"},
})
def record_message(session_id: UUID, body: MessageInput) -> MessageReceipt:
    """Store one fictional turn with an optional supplied English translation."""
    try:
        with get_engine().begin() as conn:
            session = conn.execute(
                select(CallSession.disconnected_at, Call.ended_at)
                .join(Call, Call.call_id == CallSession.call_id)
                .where(CallSession.session_id == session_id)
                .with_for_update(of=Call)
            ).one_or_none()
            if session is None:
                raise HTTPException(404, "Session not found")
            # Recheck the session after acquiring the same call lock as reconnect.
            closed = conn.scalar(select(CallSession.disconnected_at).where(
                CallSession.session_id == session_id
            ).with_for_update())
            if session.ended_at is not None or closed is not None:
                raise HTTPException(409, "Session closed")
            message_id = conn.scalar(
                insert(Message).values(session_id=session_id, **body.model_dump())
                .on_conflict_do_nothing(index_elements=["session_id", "turn_no"])
                .returning(Message.message_id)
            )
            if message_id is None:
                raise HTTPException(409, "Turn already recorded")
            return MessageReceipt(message_id=message_id, turn_no=body.turn_no)
    except (SQLAlchemyError, ValueError, OSError):
        raise HTTPException(503, "Storage unavailable") from None


class HistoryMessage(MessageReceipt):
    speaker: str
    language_code: str
    original_text: str
    english_translation: str | None
    recorded_at: datetime


class HistorySession(BaseModel):
    session_id: UUID
    session_no: int
    connected_at: datetime
    disconnected_at: datetime | None
    messages: list[HistoryMessage] = Field(default_factory=list)


class HistoryCall(BaseModel):
    call_id: UUID
    started_at: datetime
    ended_at: datetime | None
    sessions: list[HistorySession] = Field(default_factory=list)


class ClaimHistory(DraftOutput):
    calls: list[HistoryCall] = Field(default_factory=list)


@router.get("/claims/{claim_ref}/history", responses={
    404: {"description": "Claim not found"},
    503: {"description": "Storage unavailable"},
})
def claim_history(claim_ref: str, response: Response) -> ClaimHistory:
    """Read one fictional claim, including calls and sessions with no messages."""
    ref = claim_ref.strip()
    if not ref or chr(0) in ref:
        raise HTTPException(422, "Invalid claim request")
    response.headers["Cache-Control"] = "no-store"
    # A single ordered query keeps the entire history in one database snapshot.
    statement = (
        select(
            Claim.claim_id, Claim.claim_ref, Claim.status, Claim.created_at,
            Call.call_id, Call.started_at, Call.ended_at,
            CallSession.session_id, CallSession.session_no,
            CallSession.connected_at, CallSession.disconnected_at,
            Message.message_id, Message.turn_no, Message.speaker,
            Message.language_code, Message.original_text,
            Message.english_translation, Message.recorded_at,
        )
        .select_from(Claim)
        .outerjoin(Call, Call.claim_id == Claim.claim_id)
        .outerjoin(CallSession, CallSession.call_id == Call.call_id)
        .outerjoin(Message, Message.session_id == CallSession.session_id)
        .where(Claim.claim_ref == ref)
        .order_by(Call.started_at, Call.call_id, CallSession.session_no, Message.turn_no)
    )
    history = None
    try:
        with get_engine().connect() as conn:
            for row in conn.execute(statement).mappings():
                # Each output model selects only its own fields from the joined row.
                if history is None:
                    history = ClaimHistory.model_validate(row)
                if row["call_id"] is None:
                    continue
                if not history.calls or history.calls[-1].call_id != row["call_id"]:
                    history.calls.append(HistoryCall.model_validate(row))
                sessions = history.calls[-1].sessions
                if row["session_id"] is None:
                    continue
                if not sessions or sessions[-1].session_id != row["session_id"]:
                    sessions.append(HistorySession.model_validate(row))
                if row["message_id"] is not None:
                    sessions[-1].messages.append(HistoryMessage.model_validate(row))
    except (SQLAlchemyError, ValueError, OSError):
        raise HTTPException(503, "Storage unavailable") from None
    if history is None:
        raise HTTPException(404, "Claim not found")
    return history
