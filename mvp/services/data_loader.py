"""Load and validate NEXORA MVP datasets without mixing BPI sources."""
from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd

from mvp import config


class DataLoadError(RuntimeError):
    """Raised when an MVP dataset cannot be loaded or validated."""


def _read_csv_with_fallback(
    processed_path: Path,
    raw_path: Path,
    *,
    raw_separator: str = ";",
) -> pd.DataFrame:
    """Prefer the prepared CSV; fall back to the original source file."""
    if processed_path.is_file():
        path = processed_path
        separator = ","
    elif raw_path.is_file():
        path = raw_path
        separator = raw_separator
    else:
        raise FileNotFoundError(
            "Dataset file was not found. Expected either "
            f"'{processed_path}' or '{raw_path}'. "
            "Run 'python scripts/prepare_data.py' from the repository root."
        )

    try:
        return pd.read_csv(
            path,
            sep=separator,
            dtype=str,
            encoding="utf-8-sig",
            keep_default_na=False,
            low_memory=False,
        )
    except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as exc:
        raise DataLoadError(f"Could not read dataset '{path}': {exc}") from exc


def _require_columns(
    frame: pd.DataFrame,
    required_columns: tuple[str, ...],
    dataset_name: str,
) -> None:
    missing = [column for column in required_columns if column not in frame.columns]
    if missing:
        raise DataLoadError(
            f"{dataset_name} is missing required columns: {', '.join(missing)}"
        )


def load_bpi2014_incidents() -> pd.DataFrame:
    """Load the BPI 2014 incident table."""
    frame = _read_csv_with_fallback(
        config.BPI2014_INCIDENTS_PROCESSED,
        config.BPI2014_INCIDENTS_RAW,
    )
    _require_columns(
        frame,
        ("Incident ID", "Priority", "Impact", "Urgency", "Status", "Open Time"),
        "BPI 2014 Detail_Incident",
    )
    return frame


def load_bpi2014_activities() -> pd.DataFrame:
    """Load the BPI 2014 incident-activity table."""
    frame = _read_csv_with_fallback(
        config.BPI2014_ACTIVITIES_PROCESSED,
        config.BPI2014_ACTIVITIES_RAW,
    )
    _require_columns(
        frame,
        (
            "Incident ID",
            "DateStamp",
            "IncidentActivity_Type",
            "Assignment Group",
        ),
        "BPI 2014 Detail_Incident_Activity",
    )
    return frame


def load_bpi2014_interactions() -> pd.DataFrame:
    """Load the BPI 2014 interaction table independently."""
    frame = _read_csv_with_fallback(
        config.BPI2014_INTERACTIONS_PROCESSED,
        config.BPI2014_INTERACTIONS_RAW,
    )
    _require_columns(
        frame,
        (
            "Interaction ID",
            "Open Time (First Touch)",
            "Status",
            "Impact",
            "Priority",
            "Related Incident",
        ),
        "BPI 2014 Detail_Interaction",
    )
    return frame


def load_bpi2014_changes() -> pd.DataFrame:
    """Load the BPI 2014 change table independently."""
    frame = _read_csv_with_fallback(
        config.BPI2014_CHANGES_PROCESSED,
        config.BPI2014_CHANGES_RAW,
    )
    _require_columns(
        frame,
        (
            "Change ID",
            "Change record Open Time",
            "Risk Assessment",
            "Change Type",
        ),
        "BPI 2014 Detail_Change",
    )
    return frame


def validate_incident_activity_link(
    incidents: pd.DataFrame,
    activities: pd.DataFrame,
) -> dict[str, int]:
    """Check the shared Incident ID key without joining or changing either table."""
    _require_columns(incidents, ("Incident ID",), "BPI 2014 incidents")
    _require_columns(activities, ("Incident ID",), "BPI 2014 activities")

    incident_ids = set(
        incidents["Incident ID"].astype(str).str.strip().replace("", pd.NA).dropna()
    )
    activity_ids = (
        activities["Incident ID"].astype(str).str.strip().replace("", pd.NA).dropna()
    )
    activity_id_set = set(activity_ids)

    return {
        "incident_rows": int(len(incidents)),
        "activity_rows": int(len(activities)),
        "unique_incident_ids": int(len(incident_ids)),
        "unique_activity_incident_ids": int(len(activity_id_set)),
        "activity_ids_without_incident_match": int(len(activity_id_set - incident_ids)),
    }


def load_bpi2013_event_logs() -> Dict[str, pd.DataFrame]:
    """Load prepared BPI 2013 event logs independently; never combine them."""
    directory = config.BPI2013_PROCESSED_DIR
    if not directory.is_dir():
        raise FileNotFoundError(
            f"Prepared BPI 2013 directory not found: '{directory}'. "
            "Run 'python scripts/prepare_data.py' first."
        )

    files = sorted(directory.glob("*_normalized.csv"))
    if not files:
        raise FileNotFoundError(
            f"No normalized BPI 2013 logs found in '{directory}'. "
            "Run 'python scripts/prepare_data.py' first."
        )

    logs: Dict[str, pd.DataFrame] = {}
    for path in files:
        try:
            logs[path.stem] = pd.read_csv(
                path,
                dtype=str,
                encoding="utf-8-sig",
                keep_default_na=False,
                low_memory=False,
            )
        except (OSError, UnicodeError, pd.errors.ParserError, ValueError) as exc:
            raise DataLoadError(f"Could not read BPI 2013 log '{path}': {exc}") from exc

    return logs
