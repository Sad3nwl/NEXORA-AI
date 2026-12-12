"""Explainable, rule-based risk screening for BPI 2014 incidents.

This is a transparent MVP heuristic, not a trained predictive model.
Thresholds and evidence are returned with every incident assessment.
"""
from __future__ import annotations

from typing import Any

import pandas as pd


def _numeric_column(frame: pd.DataFrame, column: str) -> pd.Series:
    if column not in frame.columns:
        return pd.Series(float("nan"), index=frame.index)
    cleaned = frame[column].astype(str).str.extract(r"(-?\d+(?:\.\d+)?)", expand=False)
    return pd.to_numeric(cleaned, errors="coerce")


def _level_from_values(priority: float, impact: float, urgency: float,
                        reopened: bool, reassignment_outlier: bool) -> tuple[str, list[str]]:
    evidence: list[str] = []

    if priority == 1:
        evidence.append("Priority is 1 (highest recorded priority code)")
        return "CRITICAL", evidence

    if priority == 2:
        evidence.append("Priority is 2 (second-highest recorded priority code)")

    if impact == 1:
        evidence.append("Impact is 1 (highest recorded impact code)")
    if urgency == 1:
        evidence.append("Urgency is 1 (highest recorded urgency code)")
    if reopened:
        evidence.append("Reopen Time is populated")
    if reassignment_outlier:
        evidence.append("Reassignment count is at or above the dataset 95th percentile")

    if priority == 2 or (impact == 1 and urgency == 1):
        return "HIGH", evidence
    if impact == 1 or urgency == 1 or reopened or reassignment_outlier:
        return "MEDIUM", evidence
    return "LOW", ["No configured high-risk indicators were observed"]


def detect_incident_risks(incidents: pd.DataFrame) -> dict[str, Any]:
    """Assess each incident with explicit, inspectable heuristic evidence."""
    required = ("Incident ID", "Priority", "Impact", "Urgency")
    missing = [column for column in required if column not in incidents.columns]
    if missing:
        raise ValueError("Risk detection requires columns: " + ", ".join(missing))
    if incidents.empty:
        raise ValueError("Risk detection received an empty incident table.")

    priority = _numeric_column(incidents, "Priority")
    impact = _numeric_column(incidents, "Impact")
    urgency = _numeric_column(incidents, "Urgency")
    reassignment = _numeric_column(incidents, "# Reassignments")

    valid_reassignments = reassignment.dropna()
    reassignment_threshold = (
        float(valid_reassignments.quantile(0.95))
        if not valid_reassignments.empty else None
    )

    reopen_time = (
        incidents["Reopen Time"].astype(str).str.strip()
        if "Reopen Time" in incidents.columns
        else pd.Series("", index=incidents.index)
    )

    assessments: list[dict[str, Any]] = []
    for index in incidents.index:
        p = priority.loc[index]
        i = impact.loc[index]
        u = urgency.loc[index]
        reassignment_count = reassignment.loc[index]
        reopened = bool(reopen_time.loc[index]) and reopen_time.loc[index].casefold() not in {
            "nan", "none", "null"
        }
        reassignment_outlier = (
            reassignment_threshold is not None
            and pd.notna(reassignment_count)
            and reassignment_count >= reassignment_threshold
        )

        level, evidence = _level_from_values(
            float(p) if pd.notna(p) else float("nan"),
            float(i) if pd.notna(i) else float("nan"),
            float(u) if pd.notna(u) else float("nan"),
            reopened,
            reassignment_outlier,
        )
        assessments.append({
            "incident_id": str(incidents.at[index, "Incident ID"]).strip(),
            "risk_level": level,
            "evidence": evidence,
            "priority": None if pd.isna(p) else int(p),
            "impact": None if pd.isna(i) else int(i),
            "urgency": None if pd.isna(u) else int(u),
            "reassignment_count": (
                None if pd.isna(reassignment_count) else float(reassignment_count)
            ),
            "reopened": reopened,
        })

    result = pd.DataFrame(assessments)
    distribution = {
        level: int((result["risk_level"] == level).sum())
        for level in ("CRITICAL", "HIGH", "MEDIUM", "LOW")
    }
    ranked = result.copy()
    rank_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    ranked["_rank"] = ranked["risk_level"].map(rank_order)
    ranked = ranked.sort_values(
        ["_rank", "reassignment_count"],
        ascending=[True, False],
        na_position="last",
    ).drop(columns="_rank")

    return {
        "total_assessed": int(len(result)),
        "risk_distribution": distribution,
        "reassignment_95th_percentile": reassignment_threshold,
        "threshold_note": (
            "Reassignment outlier threshold is calculated from the current "
            "incident dataset's 95th percentile; it is a screening heuristic."
        ),
        "method_note": (
            "Rule-based screening, not a trained ML model and not a prediction "
            "of future incidents or SLA breaches. Missing values do not trigger "
            "risk indicators by themselves."
        ),
        "top_risk_incidents": ranked.head(10).to_dict(orient="records"),
    }
