# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Phase 2 history models. Importing this file does not connect to Neon."""
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Alembic uses Base.metadata to find the table definitions."""


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (
        CheckConstraint("status IN ('draft', 'in_review', 'closed')", name="ck_claim_status"),
        CheckConstraint("trim(claim_ref) <> ''", name="ck_claim_ref"),
    )
    claim_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    claim_ref: Mapped[str] = mapped_column(unique=True)
    status: Mapped[str] = mapped_column(server_default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Call(Base):
    __tablename__ = "calls"
    __table_args__ = (
        CheckConstraint("ended_at >= started_at", name="ck_call_times"),
        Index("ix_calls_history", "claim_id", "started_at", "call_id"),
    )
    call_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # A call can begin before the claim has been identified.
    claim_id: Mapped[UUID | None] = mapped_column(ForeignKey("claims.claim_id"))
    # The caller of the API must reuse the original request ID on retries.
    request_id: Mapped[UUID] = mapped_column(unique=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CallSession(Base):
    __tablename__ = "call_sessions"
    __table_args__ = (
        UniqueConstraint("call_id", "session_no", name="uq_session_per_call"),
        CheckConstraint("session_no > 0", name="ck_session_no"),
        CheckConstraint("disconnected_at >= connected_at", name="ck_session_times"),
    )
    session_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    call_id: Mapped[UUID] = mapped_column(ForeignKey("calls.call_id"))
    session_no: Mapped[int]
    connected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    disconnected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        UniqueConstraint("session_id", "turn_no", name="uq_turn_per_session"),
        CheckConstraint("turn_no > 0", name="ck_turn_no"),
        CheckConstraint("speaker IN ('caller', 'assistant', 'handler')", name="ck_speaker"),
        CheckConstraint("trim(original_text) <> ''", name="ck_message_text"),
        CheckConstraint("trim(language_code) <> ''", name="ck_message_language"),
    )
    message_id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("call_sessions.session_id"))
    turn_no: Mapped[int]
    speaker: Mapped[str]
    language_code: Mapped[str]
    original_text: Mapped[str]
    english_translation: Mapped[str | None]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


if __name__ == "__main__":
    for table in Base.metadata.sorted_tables:
        print(table.name)
