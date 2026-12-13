"""Approval-gated local action execution for the NEXORA AI MVP.

This module creates local escalation tasks only. It never changes a live ITSM
ticket or invokes an external operational API.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_ALLOWED_ACTIONS = {
    "Escalate for immediate human review": "ESCALATE_FOR_HUMAN_REVIEW",
    "Prioritize technical review": "PRIORITIZE_TECHNICAL_REVIEW",
}


def execute_approved_action(
    decision_record: dict[str, Any],
    queue_path: Path,
) -> dict[str, Any]:
    """Queue a supported action only when the decision is explicitly approved.

    Repeated requests for the same incident and action are idempotent: the
    existing queue item is returned rather than appended a second time.
    """
    if not isinstance(decision_record, dict):
        raise TypeError("decision_record must be a dictionary.")

    if decision_record.get("approval_status") != "APPROVED":
        raise PermissionError("Action execution requires an APPROVED decision.")

    incident_id = str(decision_record.get("incident_id", "")).strip()
    if not incident_id:
        raise ValueError("An incident_id is required to execute an action.")

    recommended_action = str(
        decision_record.get("recommended_action", "")
    ).strip()
    action_type = _ALLOWED_ACTIONS.get(recommended_action)
    if action_type is None:
        raise ValueError("The recommended action is not in the execution allowlist.")

    queue_path = Path(queue_path)
    queue_path.parent.mkdir(parents=True, exist_ok=True)

    if queue_path.exists():
        with queue_path.open("r", encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue
                existing = json.loads(line)
                if (
                    existing.get("incident_id") == incident_id
                    and existing.get("action_type") == action_type
                ):
                    return {**existing, "duplicate": True}

    record = {
        "action_id": str(uuid.uuid4()),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "incident_id": incident_id,
        "risk_level": str(decision_record.get("risk_level", "UNKNOWN")),
        "action_type": action_type,
        "recommended_action": recommended_action,
        "approval_status": "APPROVED",
        "reviewer": str(decision_record.get("reviewer", "local_operator")),
        "execution_status": "QUEUED",
        "execution_target": "LOCAL_ESCALATION_QUEUE",
        "external_system_modified": False,
    }

    with queue_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")

    return {**record, "duplicate": False}
