"""Tests for the optional SQLAlchemy persistence layer."""
from __future__ import annotations

import os
import unittest
from datetime import datetime
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from mvp.database import AuditEvent, Base, read_audit_events, save_audit_event


class DatabasePersistenceTests(unittest.TestCase):
    def test_audit_event_model_persists_payload(self):
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        record = {
            "timestamp_utc": "2026-12-25T18:00:00+00:00",
            "event_type": "HUMAN_DECISION",
            "incident_id": "IM0001",
            "approval_status": "APPROVED",
        }
        event = AuditEvent(
            timestamp_utc=datetime.fromisoformat(record["timestamp_utc"]),
            event_type=record["event_type"],
            incident_id=record["incident_id"],
            payload=record,
        )
        with factory() as session:
            session.add(event)
            session.commit()
            saved = session.query(AuditEvent).one()
            self.assertEqual(saved.payload["approval_status"], "APPROVED")

    def test_missing_database_url_signals_jsonl_fallback(self):
        with patch.dict(os.environ, {"DATABASE_URL": ""}):
            self.assertIsNone(read_audit_events())
            self.assertFalse(save_audit_event({
                "timestamp_utc": "2026-12-25T18:00:00+00:00",
                "event_type": "TEST",
            }))


if __name__ == "__main__":
    unittest.main()
