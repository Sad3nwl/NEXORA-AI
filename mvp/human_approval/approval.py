"""Human approval gate for proposed NEXORA AI actions."""
from __future__ import annotations
#Human_Approval
from typing import Any


def record_human_decision(recommendation: dict[str, Any], decision: str,
                          reviewer: str = "local_operator") -> dict[str, Any]:
    """Validate and represent a human decision; never execute the action."""
    if not isinstance(recommendation, dict) or not recommendation.get("incident_id"):
        raise ValueError("A recommendation with an incident_id is required.")

    normalized = str(decision).strip().casefold()
    if normalized not in {"approve", "reject"}:
        raise ValueError("decision must be either 'approve' or 'reject'.")

    if not recommendation.get("requires_human_approval", True):
        raise ValueError("This recommendation does not require human approval.")

    return {
        "incident_id": str(recommendation["incident_id"]),
        "risk_level": str(recommendation.get("risk_level", "UNKNOWN")),
        "recommended_action": str(recommendation.get("recommended_action", "")),
        "reviewer": str(reviewer).strip() or "local_operator",
        "decision": normalized.upper(),
        "approval_status": "APPROVED" if normalized == "approve" else "REJECTED",
        "execution_status": "NOT_EXECUTED",
    }
