"""Turn risk assessments into explainable, non-executing recommendations.

The agent supports human decision-making. It does not execute operational
changes or claim that a risk level is a probability of failure.
"""
from __future__ import annotations

from typing import Any


def _recommendation_for(item: dict[str, Any]) -> tuple[str, str]:
    evidence = item.get("evidence") or []
    evidence_text = " ".join(str(value).casefold() for value in evidence)

    if item.get("risk_level") == "CRITICAL":
        return (
            "Escalate for immediate human review",
            "The incident has the highest recorded priority code. "
            "A responsible IT operator should validate the incident and "
            "decide the next operational step.",
        )

    if item.get("risk_level") == "HIGH":
        return (
            "Prioritize technical review",
            "The incident has a high-priority indicator. Review its impact, "
            "urgency, ownership, and current status before taking action.",
        )

    if "reopen time" in evidence_text:
        return (
            "Review the previous resolution",
            "The incident has a recorded reopen time. Check the resolution "
            "notes and confirm whether the underlying issue has returned.",
        )

    if "reassignment" in evidence_text:
        return (
            "Review assignment history",
            "The incident meets the dataset-based reassignment outlier "
            "threshold. Check handoffs and confirm the responsible team.",
        )

    if "impact" in evidence_text or "urgency" in evidence_text:
        return (
            "Review service impact and urgency",
            "At least one impact or urgency indicator is present. Confirm "
            "the affected service and whether prioritization is appropriate.",
        )

    return (
        "Continue routine monitoring",
        "No configured risk indicator was observed in this assessment. "
        "This does not guarantee that the incident is risk-free.",
    )


def generate_decision_support(risk_report: dict[str, Any]) -> dict[str, Any]:
    """Generate recommendations for the ranked incidents in a risk report."""
    if not isinstance(risk_report, dict):
        raise TypeError("risk_report must be a dictionary.")

    incidents = risk_report.get("top_risk_incidents")
    if not isinstance(incidents, list):
        raise ValueError("risk_report must contain a top_risk_incidents list.")

    recommendations = []
    for item in incidents:
        if not isinstance(item, dict) or not item.get("incident_id"):
            continue
        action, rationale = _recommendation_for(item)
        recommendations.append({
            "incident_id": str(item["incident_id"]),
            "risk_level": str(item.get("risk_level", "UNKNOWN")),
            "evidence": list(item.get("evidence") or []),
            "recommended_action": action,
            "rationale": rationale,
            "requires_human_approval": True,
            "execution_status": "NOT_EXECUTED",
        })

    return {
        "recommendations": recommendations,
        "recommendation_count": len(recommendations),
        "method_note": (
            "Recommendations are rule-based decision support, not autonomous "
            "actions. A human must review and approve any operational action."
        ),
    }
