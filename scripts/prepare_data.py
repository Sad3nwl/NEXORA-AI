#!/usr/bin/env python3
"""Prepare separate, normalized development datasets for BPI 2013 and BPI 2014.

The two BPI challenges have different schemas and identifiers. This script
preserves each source table independently and adds a small set of common
metadata columns for downstream analysis. It does not join records across
sources or across BPI 2014 tables.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from inspect_xes import inspect_log  # noqa: E402


BPI2014_TABLES: dict[str, dict[str, str]] = {
    "Detail_Incident.csv": {
        "record_id": "Incident ID",
        "event_timestamp": "Open Time",
        "status": "Status",
        "impact": "Impact",
        "priority": "Priority",
        "case_id": "Incident ID",
    },
    "Detail_Incident_Activity (1).csv": {
        "record_id": "IncidentActivity_Number",
        "event_timestamp": "DateStamp",
        "activity": "IncidentActivity_Type",
        "assignment_group": "Assignment Group",
        "related_incident_id": "Incident ID",
        "case_id": "Incident ID",
    },
    "Detail_Interaction.csv": {
        "record_id": "Interaction ID",
        "event_timestamp": "Open Time (First Touch)",
        "status": "Status",
        "impact": "Impact",
        "priority": "Priority",
        "related_incident_id": "Related Incident",
    },
    "Detail_Change.csv": {
        "record_id": "Change ID",
        "event_timestamp": "Change record Open Time",
        "risk_assessment": "Risk Assessment",
        "activity": "Change Type",
    },
}

COMMON_COLUMNS = [
    "source_dataset",
    "source_table",
    "record_id",
    "case_id",
    "event_timestamp",
    "activity",
    "status",
    "impact",
    "priority",
    "assignment_group",
    "related_incident_id",
    "risk_assessment",
]


def read_source_csv(path: Path) -> tuple[pd.DataFrame, dict[str, int]]:
    """Read a BPI 2014 CSV and remove only completely empty rows/columns."""
    frame = pd.read_csv(
        path,
        sep=";",
        dtype=str,
        encoding="utf-8-sig",
        keep_default_na=False,
        skip_blank_lines=True,
        on_bad_lines="warn",
    )

    original_rows, original_columns = frame.shape
    # Remove export artifacts such as Unnamed columns only when they are empty.
    empty_columns = [
        column for column in frame.columns
        if frame[column].astype(str).str.strip().eq("").all()
    ]
    frame = frame.drop(columns=empty_columns)

    # Remove rows only when every remaining source field is empty.
    empty_rows = frame.astype(str).apply(
        lambda column: column.str.strip().eq("")
    ).all(axis=1)
    removed_rows = int(empty_rows.sum())
    frame = frame.loc[~empty_rows].reset_index(drop=True)

    # Remove only exact full-row duplicates. Repeated IDs with different
    # source attributes (for example, one Change ID linked to multiple CIs)
    # are legitimate records and must be retained.
    removed_exact_duplicates = int(frame.duplicated().sum())
    frame = frame.drop_duplicates().reset_index(drop=True)

    cleanup = {
        "removed_empty_rows": removed_rows,
        "removed_empty_columns": len(empty_columns),
        "removed_exact_duplicate_rows": removed_exact_duplicates,
        "original_rows": int(original_rows),
        "original_columns": int(original_columns),
        "rows_after_cleanup": int(len(frame)),
    }
    return frame, cleanup


def normalize_table(
    frame: pd.DataFrame,
    source_dataset: str,
    source_table: str,
    mapping: dict[str, str],
) -> pd.DataFrame:
    """Add common fields while retaining every original source column."""
    normalized = pd.DataFrame(index=frame.index)
    normalized["source_dataset"] = source_dataset
    normalized["source_table"] = source_table

    for target in COMMON_COLUMNS:
        source_column = mapping.get(target)
        if source_column and source_column in frame.columns:
            normalized[target] = frame[source_column].astype(str)
        else:
            normalized[target] = ""

    # Keep the source columns intact for traceability and future analysis.
    return pd.concat([normalized, frame.reset_index(drop=True)], axis=1)


def inspect_frame(frame: pd.DataFrame) -> dict[str, Any]:
    """Return basic data-quality statistics without changing source values."""
    missing_by_column = {
        str(column): int(frame[column].astype(str).str.strip().eq("").sum())
        for column in frame.columns
    }
    return {
        "rows": int(len(frame)),
        "columns": int(len(frame.columns)),
        "duplicate_rows": int(frame.duplicated().sum()),
        "empty_values_by_column": missing_by_column,
    }


def prepare_bpi2014(data_dir: Path, output_dir: Path) -> list[dict[str, Any]]:
    """Prepare each BPI 2014 table independently."""
    summaries: list[dict[str, Any]] = []
    output_dir.mkdir(parents=True, exist_ok=True)

    for filename, mapping in BPI2014_TABLES.items():
        source_path = data_dir / filename
        if not source_path.exists():
            summaries.append({
                "source_dataset": "BPI_2014",
                "source_file": filename,
                "status": "missing",
                "message": f"Source file not found: {source_path}",
            })
            continue

        frame, cleanup = read_source_csv(source_path)
        normalized = normalize_table(
            frame, "BPI_2014", filename, mapping
        )
        output_name = source_path.stem.replace(" ", "_").replace("(", "").replace(")", "")
        output_path = output_dir / f"{output_name}_normalized.csv"
        normalized.to_csv(output_path, index=False, encoding="utf-8-sig")

        summaries.append({
            "source_dataset": "BPI_2014",
            "source_file": filename,
            "output_file": str(output_path),
            "status": "processed",
            "cleanup": cleanup,
            "quality": inspect_frame(frame),
            "source_columns": [str(column) for column in frame.columns],
        })

    return summaries


def prepare_bpi2013(data_dir: Path, output_dir: Path) -> list[dict[str, Any]]:
    """Flatten and normalize each BPI 2013 XES log independently."""
    summaries: list[dict[str, Any]] = []
    output_dir.mkdir(parents=True, exist_ok=True)
    xes_files = sorted(data_dir.glob("*.xes.gz"))

    if not xes_files:
        return [{
            "source_dataset": "BPI_2013",
            "status": "missing",
            "message": f"No .xes.gz files found in {data_dir}",
        }]

    for xes_path in xes_files:
        xes_summary = inspect_log(xes_path, output_dir)
        exported_csv = Path(xes_summary["exported_csv"])
        frame = pd.read_csv(exported_csv, dtype=str, keep_default_na=False)

        normalized = pd.DataFrame(index=frame.index)
        normalized["source_dataset"] = "BPI_2013"
        normalized["source_table"] = xes_path.name
        normalized["record_id"] = ""
        normalized["case_id"] = frame.get("case_id", "")
        normalized["event_timestamp"] = frame.get("time:timestamp", "")
        normalized["activity"] = frame.get("concept:name", "")
        normalized["status"] = frame.get("lifecycle:transition", "")
        normalized["impact"] = frame.get("impact", "")
        normalized["priority"] = ""
        normalized["assignment_group"] = frame.get("org:group", "")
        normalized["related_incident_id"] = ""
        normalized["risk_assessment"] = ""

        raw_frame = frame.rename(
            columns={
                column: f"raw_{column}"
                for column in frame.columns
                if column in COMMON_COLUMNS
            }
        )
        normalized = pd.concat(
            [normalized, raw_frame.reset_index(drop=True)], axis=1
        )
        output_name = xes_path.name.removesuffix(".xes.gz")
        output_path = output_dir / f"{output_name}_normalized.csv"
        normalized.to_csv(output_path, index=False, encoding="utf-8-sig")

        summaries.append({
            "source_dataset": "BPI_2013",
            "source_file": xes_path.name,
            "output_file": str(output_path),
            "status": "processed",
            "traces": xes_summary["trace_count"],
            "events": xes_summary["event_count"],
            "quality": inspect_frame(frame),
            "source_attributes": list(frame.columns),
        })

    return summaries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir", type=Path, default=ROOT / "data",
        help="Root data directory containing BPI 2014 CSV files and bpi2013/.",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=ROOT / "data" / "processed",
        help="Directory for generated normalized CSVs and JSON report.",
    )
    args = parser.parse_args()

    try:
        bpi2013_summaries = prepare_bpi2013(
            args.data_dir / "bpi2013",
            args.output_dir / "bpi2013",
        )
        bpi2014_summaries = prepare_bpi2014(
            args.data_dir,
            args.output_dir / "bpi2014",
        )
        report = {
            "project": "NEXORA AI",
            "purpose": "MVP data preparation",
            "data_sources": ["BPI_2013", "BPI_2014"],
            "important_note": (
                "Sources and source tables are processed independently. "
                "No cross-source or cross-table joins are performed."
            ),
            "bpi2013": bpi2013_summaries,
            "bpi2014": bpi2014_summaries,
        }
        args.output_dir.mkdir(parents=True, exist_ok=True)
        report_path = args.output_dir / "data_preparation_report.json"
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        print(f"\nReport written to: {report_path}")
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        raise SystemExit(f"Data preparation failed: {exc}") from exc


if __name__ == "__main__":
    main()
