"""Unsupervised anomaly screening for BPI 2014 incidents.

Isolation Forest highlights unusual combinations in incident attributes.
It is a triage signal, not a probability, supervised prediction, or SLA forecast.
Only incident attributes available in the current incident table are used.
"""
from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer


FEATURE_COLUMNS = (
    "Priority",
    "Impact",
    "Urgency",
    "# Reassignments",
)
CONTAMINATION = 0.05
RANDOM_STATE = 42


def _numeric_feature(series: pd.Series) -> pd.Series:
    values = series.astype(str).str.extract(
        r"(-?\\d+(?:\\.\\d+)?)", expand=False
    )
    return pd.to_numeric(values, errors="coerce")


def detect_incident_anomalies(incidents: pd.DataFrame) -> dict[str, Any]:
    """Fit an Isolation Forest baseline and rank unusual incident records."""
    if not isinstance(incidents, pd.DataFrame):
        raise TypeError("incidents must be a pandas DataFrame.")
    if incidents.empty:
        raise ValueError("Anomaly detection received an empty incident table.")
    if "Incident ID" not in incidents.columns:
        raise ValueError("Anomaly detection requires the 'Incident ID' column.")

    available_features = [
        column for column in FEATURE_COLUMNS if column in incidents.columns
    ]
    if not available_features and "Reopen Time" not in incidents.columns:
        raise ValueError(
            "Anomaly detection requires at least one supported incident feature."
        )

    feature_frame = pd.DataFrame(index=incidents.index)
    for column in available_features:
        feature_frame[column] = _numeric_feature(incidents[column])

    if "Reopen Time" in incidents.columns:
        reopen = incidents["Reopen Time"].astype(str).str.strip().str.casefold()
        feature_frame["Has Reopen Time"] = (
            reopen.ne("") & ~reopen.isin({"nan", "none", "null"})
        ).astype(float)

    # Remove columns that contain no observed values; impute remaining gaps.
    feature_frame = feature_frame.dropna(axis=1, how="all")
    if feature_frame.empty:
        raise ValueError("No usable numeric incident features were found.")

    imputer = SimpleImputer(strategy="median", keep_empty_features=True)
    matrix = imputer.fit_transform(feature_frame)
    if len(matrix) < 10:
        raise ValueError(
            "Isolation Forest requires at least 10 incident records for this MVP."
        )

    model = IsolationForest(
        n_estimators=100,
        contamination=CONTAMINATION,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    model.fit(matrix)
    predictions = model.predict(matrix)
    anomaly_scores = -model.score_samples(matrix)

    ranked = pd.DataFrame({
        "incident_id": incidents["Incident ID"].astype(str).str.strip().values,
        "is_anomaly": predictions == -1,
        "anomaly_score": anomaly_scores,
    })
    for column in feature_frame.columns:
        ranked[column] = feature_frame[column].values

    ranked = ranked.sort_values(
        ["is_anomaly", "anomaly_score"],
        ascending=[False, False],
    )
    anomaly_count = int((predictions == -1).sum())
    threshold = float(pd.Series(anomaly_scores).quantile(1 - CONTAMINATION))

    top_items = []
    for item in ranked.head(10).to_dict(orient="records"):
        top_items.append({
            key: (None if pd.isna(value) else (
                float(value) if isinstance(value, (float,)) else value
            ))
            for key, value in item.items()
        })

    return {
        "method": "Isolation Forest",
        "model_type": "unsupervised_anomaly_detection",
        "total_assessed": int(len(incidents)),
        "anomaly_count": anomaly_count,
        "normal_count": int(len(incidents) - anomaly_count),
        "anomaly_rate": float(anomaly_count / len(incidents)),
        "contamination_setting": CONTAMINATION,
        "anomaly_score_threshold": threshold,
        "features_used": list(feature_frame.columns),
        "random_state": RANDOM_STATE,
        "top_anomalies": top_items,
        "method_note": (
            "Unsupervised screening of unusual combinations in historical "
            "incident attributes. An anomaly is not necessarily a high-risk "
            "incident, a failure, or an SLA breach. Scores are not probabilities. "
            "No labeled accuracy is claimed."
        ),
    }
