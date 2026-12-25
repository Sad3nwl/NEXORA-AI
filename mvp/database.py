"""Optional PostgreSQL persistence for NEXORA audit events.

Set DATABASE_URL to enable database storage. Without it, the MVP keeps its
local JSONL audit log so that local development remains possible.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Integer, JSON, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    event_type: Mapped[str] = mapped_column(String(80), index=True, default="AUDIT_EVENT")
    incident_id: Mapped[str | None] = mapped_column(String(120), index=True, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)


def _database_url() -> str | None:
    value = os.getenv("DATABASE_URL", "").strip()
    if not value:
        return None
    if value.startswith("postgres://"):
        value = "postgresql://" + value[len("postgres://"):]
    if value.startswith("postgresql://"):
        value = value.replace("postgresql://", "postgresql+psycopg://", 1)
    return value


def get_session_factory():
    url = _database_url()
    if not url:
        return None
    engine = create_engine(url, pool_pre_ping=True, pool_recycle=300)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


def save_audit_event(record: dict[str, Any]) -> bool:
    factory = get_session_factory()
    if factory is None:
        return False

    payload = json.loads(json.dumps(record, ensure_ascii=False, default=str))
    timestamp = datetime.fromisoformat(
        str(record["timestamp_utc"]).replace("Z", "+00:00")
    )
    event = AuditEvent(
        timestamp_utc=timestamp,
        event_type=str(record.get("event_type", "AUDIT_EVENT")),
        incident_id=str(record["incident_id"]) if record.get("incident_id") is not None else None,
        payload=payload,
    )
    with factory() as session:
        session.add(event)
        session.commit()
    return True


def read_audit_events() -> list[dict[str, Any]] | None:
    factory = get_session_factory()
    if factory is None:
        return None
    with factory() as session:
        rows = session.scalars(select(AuditEvent).order_by(AuditEvent.id)).all()
        return [row.payload for row in rows]
