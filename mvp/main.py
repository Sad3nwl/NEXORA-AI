"""Entry point for the first NEXORA AI MVP data-loading milestone."""
from __future__ import annotations

from mvp.services.data_loader import (
    load_bpi2014_activities,
    load_bpi2014_incidents,
    load_bpi2013_event_logs,
    validate_incident_activity_link,
)
from mvp.agents.data_analysis_agent import analyze_bpi2014


def main() -> None:
    print("\n=== NEXORA AI | MVP Data Loader ===")

    incidents = load_bpi2014_incidents()
    activities = load_bpi2014_activities()
    link_report = validate_incident_activity_link(incidents, activities)

    print("\nBPI Challenge 2014")
    print(f"Incident records: {len(incidents):,}")
    print(f"Incident activity records: {len(activities):,}")
    print("Incident ID link validation:")
    for label, value in link_report.items():
        print(f"  - {label}: {value:,}")

    print("\nBPI Challenge 2013")
    event_logs = load_bpi2013_event_logs()
    for log_name, frame in event_logs.items():
        print(f"  - {log_name}: {len(frame):,} events")

    print("\nData loading completed. BPI 2013 and BPI 2014 remain separate.")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        raise SystemExit(f"\nMVP data loading failed: {exc}") from exc
