"""Descriptive analysis for BPI 2014 incident and activity records.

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
    missing_incident = [
        column for column in required_incident_columns
        if column not in incidents.columns
    ]
    missing_activity = [
        column for column in required_activity_columns
        if column not in activities.columns
    ]
    if missing_incident or missing_activity:
        details = []
        if missing_incident:
            details.append("incident table: " + ", ".join(missing_incident))
        if missing_activity:
            details.append("activity table: " + ", ".join(missing_activity))
        raise ValueError("Cannot analyze BPI 2014; missing columns: " + "; ".join(details))

    priority = incidents["Priority"].astype(str).str.strip()
    impact = incidents["Impact"].astype(str).str.strip()
    urgency = incidents["Urgency"].astype(str).str.strip()

    link_report = validate_incident_activity_link(incidents, activities)

    # The activity table is summarized independently. It is not joined to
    # incidents, so unmatched IDs remain visible in the link validation.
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
