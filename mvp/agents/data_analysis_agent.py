"""Descriptive analysis for the four BPI 2014 MVP source tables.

This module reports observed data patterns only. It does not claim to predict
future incidents or infer an SLA breach from fields that are not available.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from mvp.services.data_loader import validate_incident_activity_link


def _normalized_counts(series: pd.Series, limit: int = 10) -> list[tuple[str, int]]:
    values = series.astype(str).str.strip()
    values = values[values.ne("")]
    counts = values.value_counts().head(limit)
    return [(str(label), int(count)) for label, count in counts.items()]


def _count_matching(series: pd.Series, terms: tuple[str, ...]) -> int:
    values = series.astype(str).str.strip().str.casefold()
    return int(values.isin({term.casefold() for term in terms}).sum())


def _require_columns(
    frame: pd.DataFrame,
    required_columns: tuple[str, ...],
    dataset_name: str,
) -> None:
    missing = [column for column in required_columns if column not in frame.columns]
    if missing:
        raise ValueError(
            f"Cannot analyze {dataset_name}; missing columns: {', '.join(missing)}"
        )


def analyze_bpi2014(
    incidents: pd.DataFrame,
    activities: pd.DataFrame,
) -> dict[str, Any]:
    """Create a transparent descriptive summary of BPI 2014 incidents."""
    required_incident_columns = (
        "Incident ID", "Priority", "Impact", "Urgency", "Status",
    )
    required_activity_columns = (
        "Incident ID", "IncidentActivity_Type", "Assignment Group",
    )
    _require_columns(incidents, required_incident_columns, "incident table")
    _require_columns(activities, required_activity_columns, "incident activity table")

    priority = incidents["Priority"].astype(str).str.strip()
    impact = incidents["Impact"].astype(str).str.strip()
    urgency = incidents["Urgency"].astype(str).str.strip()
    link_report = validate_incident_activity_link(incidents, activities)

    return {
        "incident_count": int(
            incidents["Incident ID"].astype(str).str.strip().replace("", pd.NA).dropna().nunique()
        ),
        "high_priority_incidents": _count_matching(
            priority, ("1", "1 - critical", "critical", "high")
        ),
        "high_impact_incidents": _count_matching(
            impact, ("1", "1 - high", "high")
        ),
        "high_urgency_incidents": _count_matching(
            urgency, ("1", "1 - high", "high")
        ),
        "priority_distribution": _normalized_counts(priority),
        "impact_distribution": _normalized_counts(impact),
        "urgency_distribution": _normalized_counts(urgency),
        "status_distribution": _normalized_counts(incidents["Status"]),
        "top_assignment_groups": _normalized_counts(
            activities["Assignment Group"], limit=5
        ),
        "top_activity_types": _normalized_counts(
            activities["IncidentActivity_Type"], limit=5
        ),
        "link_validation": link_report,
        "analysis_note": (
            "Descriptive statistics only. Incident and activity tables have "
            "not been joined; unmatched activity IDs are retained and reported."
        ),
    }


def analyze_bpi2014_supporting_tables(
    interactions: pd.DataFrame,
    changes: pd.DataFrame,
) -> dict[str, Any]:
    """Summarize Interaction and Change tables independently without joining."""
    _require_columns(
        interactions,
        ("Interaction ID", "Status", "Priority", "Impact", "Related Incident"),
        "interaction table",
    )
    _require_columns(
        changes,
        ("Change ID", "Risk Assessment", "Change Type"),
        "change table",
    )

    related_incident_ids = (
        interactions["Related Incident"].astype(str).str.strip()
    )
    valid_related_ids = related_incident_ids[related_incident_ids.ne("")]
    return {
        "interaction_count": int(len(interactions)),
        "interaction_status_distribution": _normalized_counts(
            interactions["Status"]
        ),
        "interaction_priority_distribution": _normalized_counts(
            interactions["Priority"]
        ),
        "interaction_impact_distribution": _normalized_counts(
            interactions["Impact"]
        ),
        "interactions_with_related_incident": int(len(valid_related_ids)),
        "unique_related_incident_ids": int(valid_related_ids.nunique()),
        "change_count": int(len(changes)),
        "change_risk_assessment_distribution": _normalized_counts(
            changes["Risk Assessment"]
        ),
        "change_type_distribution": _normalized_counts(changes["Change Type"]),
        "analysis_note": (
            "Interaction and Change tables are summarized independently. "
            "No cross-table join or incident association is assumed."
        ),
    }
