#!/usr/bin/env python3
"""Inspect BPI Challenge 2013 XES event logs and optionally export flat event CSVs.

Uses only the Python standard library. Each XES trace is treated as a case and
each event is exported with its case identifier plus the event attributes.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def attributes(element: ET.Element) -> dict[str, str]:
    """Return direct XES attributes, preserving their declared keys."""
    result: dict[str, str] = {}
    for child in element:
        kind = local_name(child.tag)
        if kind in {"string", "date", "int", "float", "boolean", "id"}:
            key = child.attrib.get("key")
            if key:
                result[key] = child.attrib.get("value", "")
    return result


def inspect_log(path: Path, output_dir: Path | None) -> dict:
    trace_count = 0
    event_count = 0
    activity_counts: Counter[str] = Counter()
    impact_counts: Counter[str] = Counter()
    transition_counts: Counter[str] = Counter()
    event_keys: Counter[str] = Counter()
    missing_role = 0
    timestamps: list[str] = []
    csv_rows: list[dict[str, str]] = []
    csv_fields: set[str] = {"case_id"}

    with gzip.open(path, "rb") as source:
        for _, element in ET.iterparse(source, events=("end",)):
            if local_name(element.tag) != "trace":
                continue

            trace_attrs = attributes(element)
            case_id = trace_attrs.get("concept:name", f"trace_{trace_count + 1}")
            trace_count += 1

            for event in element:
                if local_name(event.tag) != "event":
                    continue
                row = {"case_id": case_id, **attributes(event)}
                event_count += 1
                csv_fields.update(row.keys())
                activity_counts[row.get("concept:name", "(missing)")] += 1
                impact_counts[row.get("impact", "(missing)")] += 1
                transition_counts[row.get("lifecycle:transition", "(missing)")] += 1
                if not row.get("org:role"):
                    missing_role += 1
                timestamp = row.get("time:timestamp")
                if timestamp:
                    timestamps.append(timestamp)
                event_keys.update(k for k in row if k != "case_id")
                csv_rows.append(row)

            element.clear()

    summary = {
        "file": path.name,
        "trace_count": trace_count,
        "event_count": event_count,
        "event_attributes": dict(event_keys.most_common()),
        "activity_counts": dict(activity_counts.most_common()),
        "impact_counts": dict(impact_counts.most_common()),
        "lifecycle_transition_counts": dict(transition_counts.most_common()),
        "events_missing_org_role": missing_role,
        "timestamp_min": min(timestamps) if timestamps else None,
        "timestamp_max": max(timestamps) if timestamps else None,
        "notes": [
            "A trace is treated as a case; each event is one row in the optional CSV.",
            "Source logs are kept separate; cross-log joins require validated keys.",
            "Timestamp strings are preserved as supplied by the XES source.",
        ],
    }

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        csv_path = output_dir / f"{path.name.removesuffix('.xes.gz')}_events.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as target:
            writer = csv.DictWriter(target, fieldnames=sorted(csv_fields), extrasaction="ignore")
            writer.writeheader()
            writer.writerows(csv_rows)
        summary["exported_csv"] = str(csv_path)

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dir", type=Path, default=Path("data/bpi2013"),
        help="Directory containing *.xes.gz files (default: data/bpi2013)",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("data/processed/bpi2013"),
        help="Directory for summaries and optional CSV exports",
    )
    parser.add_argument(
        "--export-csv", action="store_true",
        help="Flatten each XES event log into a CSV file",
    )
    args = parser.parse_args()

    files = sorted(args.input_dir.glob("*.xes.gz"))
    if not files:
        raise SystemExit(f"No .xes.gz files found in {args.input_dir}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summaries = [
        inspect_log(path, args.output_dir if args.export_csv else None)
        for path in files
    ]
    summary_path = args.output_dir / "xes_summary.json"
    summary_path.write_text(
        json.dumps(summaries, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summaries, indent=2, ensure_ascii=False))
    print(f"\nSummary written to: {summary_path}")


if __name__ == "__main__":
    main()
