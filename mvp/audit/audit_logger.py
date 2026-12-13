"""Append-only JSON Lines audit log for human review decisions."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def write_audit_event(event: dict[str, Any], log_path: Path) -> dict[str, Any]:
    if not isinstance(event, dict):
        raise TypeError("event must be a dictionary.")

    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        **event,
    }
    with log_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False, default=str) + "\\n")
    return record
