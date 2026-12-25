"""Append-only audit logging with PostgreSQL and JSONL fallback."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mvp.database import save_audit_event


def write_audit_event(event: dict[str, Any], log_path: Path) -> dict[str, Any]:
    if not isinstance(event, dict):
        raise TypeError("event must be a dictionary.")

    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        **event,
    }

    # PostgreSQL is used when DATABASE_URL is configured. JSONL remains the
    # local/offline fallback when no database URL is supplied.
    if not save_audit_event(record):
        log_path = Path(log_path)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")

    return record
