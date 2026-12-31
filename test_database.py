# © Dinesan Salimkumar. All rights reserved for original contributions.
"""Offline model checks. No Neon credentials or network access required."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, event, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import NullPool

from models import Base, Claim, Call, CallSession, Message


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "test.sqlite"
        self.engine = create_engine(f"sqlite:///{path}", poolclass=NullPool)
        self.addCleanup(self.engine.dispose)

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        self.claim = uuid4()
        self.call = uuid4()
        self.request = uuid4()
        self.session = uuid4()
        with self.engine.begin() as db:
            db.execute(insert(Claim).values(claim_id=self.claim, claim_ref="DEMO-001"))
            db.execute(insert(Call).values(call_id=self.call, claim_id=self.claim,
                                           request_id=self.request))
            db.execute(insert(CallSession).values(session_id=self.session,
                                                   call_id=self.call, session_no=1))

    def test_history_after_reconnection(self):
        reconnect, follow_up, second_session = uuid4(), uuid4(), uuid4()
        turns = [
            (self.session, 1, "Hola", "Hello"),
            (self.session, 2, "¿Está a salvo?", "Are you safe?"),
            (reconnect, 1, "Sí", "Yes"),
            (second_session, 1, "Tengo un testigo", "I have a witness"),
        ]
        with self.engine.begin() as db:
            db.execute(insert(CallSession).values(session_id=reconnect,
                                                   call_id=self.call, session_no=2))
            db.execute(insert(Call).values(call_id=follow_up, claim_id=self.claim,
                                           request_id=uuid4()))
            db.execute(insert(CallSession).values(session_id=second_session,
                                                   call_id=follow_up, session_no=1))
            for sid, turn, original, english in reversed(turns):
                db.execute(insert(Message).values(
                    session_id=sid, turn_no=turn, language_code="es",
                    speaker="assistant" if turn == 2 else "caller",
                    original_text=original, english_translation=english))

        query = (select(Call.call_id, CallSession.session_no, Message.turn_no,
                        Message.original_text, Message.english_translation)
                 .select_from(Claim).join(Call).join(CallSession).join(Message)
                 .where(Claim.claim_ref == "DEMO-001")
                 .order_by(CallSession.session_no, Message.turn_no))
        with self.engine.connect() as db:
            rows = db.execute(query).all()
        self.assertEqual(len(rows), 4)
        self.assertEqual([tuple(row[1:]) for row in rows if row[0] == self.call],
                         [(1, 1, "Hola", "Hello"), (1, 2, "¿Está a salvo?", "Are you safe?"),
                          (2, 1, "Sí", "Yes")])
        self.assertEqual([tuple(row[1:]) for row in rows if row[0] == follow_up],
                         [(1, 1, "Tengo un testigo", "I have a witness")])

    def rejected(self, statement, reason):
        with self.assertRaises(IntegrityError) as error:
            with self.engine.begin() as db:
                db.execute(statement)
        self.assertEqual(error.exception.orig.sqlite_errorname, "SQLITE_CONSTRAINT_" + reason)

    def test_duplicate_turn(self):
        message = insert(Message).values(session_id=self.session, turn_no=1,
            speaker="caller", original_text="Hello", language_code="en")
        with self.engine.begin() as db:
            db.execute(message)
        self.rejected(message, "UNIQUE")

    def test_duplicate_session_number(self):
        self.rejected(insert(CallSession).values(call_id=self.call, session_no=1), "UNIQUE")

    def test_duplicate_request(self):
        self.rejected(insert(Call).values(claim_id=self.claim, request_id=self.request), "UNIQUE")

    def test_missing_claim(self):
        self.rejected(insert(Call).values(claim_id=uuid4(), request_id=uuid4()), "FOREIGNKEY")

    def test_invalid_status(self):
        self.rejected(insert(Claim).values(claim_ref="BAD", status="invalid"), "CHECK")

    def test_failed_call_rolls_back_new_claim(self):
        with self.assertRaises(IntegrityError):
            with self.engine.begin() as db:
                key = uuid4()
                db.execute(insert(Claim).values(claim_id=key, claim_ref="TEMP"))
                db.execute(insert(Call).values(claim_id=key, request_id=self.request))
        with self.engine.connect() as db:
            self.assertEqual(db.scalars(select(Claim.claim_ref)).all(), ["DEMO-001"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
