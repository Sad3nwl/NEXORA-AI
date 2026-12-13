"""Central orchestration for the NEXORA AI BPI 2014 MVP workflow."""
from __future__ import annotations

from typing import Any, Callable

from mvp.services.data_loader import (
    load_bpi2014_activities,
    load_bpi2014_changes,
    load_bpi2014_incidents,
    load_bpi2014_interactions,
    validate_incident_activity_link,
)
from mvp.agents.data_analysis_agent import (
    analyze_bpi2014,
    analyze_bpi2014_supporting_tables,
)
from mvp.agents.risk_detection_agent import detect_incident_risks
from mvp.agents.anomaly_detection_agent import detect_incident_anomalies
from mvp.agents.decision_support_agent import generate_decision_support


class OrchestrationError(RuntimeError):
    """Identify the workflow stage that failed and preserve the original error."""


def _run_stage(
    stage_name: str,
    operation: Callable[[], Any],
    completed_stages: list[str],
) -> Any:
    """Run one workflow stage and add useful context to failures."""
    try:
        result = operation()
    except Exception as exc:
        completed = ", ".join(completed_stages) if completed_stages else "none"
        raise OrchestrationError(
            f"Workflow stage '{stage_name}' failed: {exc}. "
            f"Stages completed before failure: {completed}."
        ) from exc
    completed_stages.append(stage_name)
    return result


def run_mvp_workflow() -> dict[str, Any]:
    """Load, analyze, screen anomalies and risks, then recommend for BPI 2014.

    Human approval and action handling are intentionally left to the application
    entry point so that the orchestration layer does not read console input.
    """
    completed: list[str] = []

    incidents = _run_stage("load_incidents", load_bpi2014_incidents, completed)
    activities = _run_stage("load_activities", load_bpi2014_activities, completed)
    interactions = _run_stage("load_interactions", load_bpi2014_interactions, completed)
    changes = _run_stage("load_changes", load_bpi2014_changes, completed)

    link_report = _run_stage(
        "validate_incident_activity_link",
        lambda: validate_incident_activity_link(incidents, activities),
        completed,
    )
    analysis = _run_stage(
        "analyze_incidents_and_activities",
        lambda: analyze_bpi2014(incidents, activities),
        completed,
    )
    supporting_analysis = _run_stage(
        "analyze_interactions_and_changes",
        lambda: analyze_bpi2014_supporting_tables(interactions, changes),
        completed,
    )
    risk_report = _run_stage(
        "detect_incident_risks",
        lambda: detect_incident_risks(incidents),
        completed,
    )
    anomaly_report = _run_stage(
        "detect_incident_anomalies",
        lambda: detect_incident_anomalies(incidents),
        completed,
    )
    decision_report = _run_stage(
        "generate_decision_support",
        lambda: generate_decision_support(risk_report),
        completed,
    )

    return {
        "workflow_status": "COMPLETED",
        "completed_stages": completed,
        "incidents": incidents,
        "activities": activities,
        "interactions": interactions,
        "changes": changes,
        "link_report": link_report,
        "analysis": analysis,
        "supporting_analysis": supporting_analysis,
        "risk_report": risk_report,
        "anomaly_report": anomaly_report,
        "decision_report": decision_report,
    }
