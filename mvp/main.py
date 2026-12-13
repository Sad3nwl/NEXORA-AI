"""Entry point for the first NEXORA AI MVP data-loading milestone."""
from __future__ import annotations

from mvp.services.data_loader import (
    load_bpi2014_activities,
    load_bpi2014_incidents,
    load_bpi2013_event_logs,
    validate_incident_activity_link,
)
from mvp.agents.data_analysis_agent import analyze_bpi2014
from mvp.agents.risk_detection_agent import detect_incident_risks
from mvp.agents.decision_support_agent import generate_decision_support
from mvp.human_approval.approval import record_human_decision
from mvp.audit.audit_logger import write_audit_event
from mvp.config import PROJECT_ROOT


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

    print("\nBPI 2014 initial analysis")
    analysis = analyze_bpi2014(incidents, activities)
    print(f"  - Unique incidents analyzed: {analysis['incident_count']:,}")
    print(f"  - Priority code 1 incidents: {analysis['high_priority_incidents']:,}")
    print(f"  - Impact code 1 incidents: {analysis['high_impact_incidents']:,}")
    print(f"  - Urgency code 1 incidents: {analysis['high_urgency_incidents']:,}")
    print("  - Priority distribution:")
    for label, count in analysis["priority_distribution"]:
        print(f"      {label}: {count:,}")
    print("  - Impact distribution:")
    for label, count in analysis["impact_distribution"]:
        print(f"      {label}: {count:,}")
    print("  - Urgency distribution:")
    for label, count in analysis["urgency_distribution"]:
        print(f"      {label}: {count:,}")
    print("  - Top assignment groups (activity-record counts, not incident counts):")
    for label, count in analysis["top_assignment_groups"]:
        print(f"      {label}: {count:,}")
    print("  - Top activity types:")
    for label, count in analysis["top_activity_types"]:
        print(f"      {label}: {count:,}")
    print(f"  - Unmatched activity Incident IDs: {analysis['link_validation']['activity_ids_without_incident_match']:,}")

    print("\nBPI 2014 risk screening (rule-based MVP)")
    risk_report = detect_incident_risks(incidents)
    print(f"  - Incidents assessed: {risk_report['total_assessed']:,}")
    print("  - Risk distribution:")
    for level, count in risk_report["risk_distribution"].items():
        print(f"      {level}: {count:,}")
    print(f"  - Reassignment 95th-percentile threshold: {risk_report['reassignment_95th_percentile']}")
    print("  - Top risk cases:")
    for item in risk_report["top_risk_incidents"][:5]:
        reasons = "; ".join(item["evidence"])
        print(f"      {item['incident_id']} | {item['risk_level']} | {reasons}")

    print("\nDecision Support recommendations (human approval required)")
    decision_report = generate_decision_support(risk_report)
    print(f"  - Recommendations generated: {decision_report['recommendation_count']:,}")
    for recommendation in decision_report["recommendations"][:5]:
        print(
            f"      {recommendation['incident_id']} | "
            f"{recommendation['risk_level']} | "
            f"{recommendation['recommended_action']}"
        )
        print(f"        Reason: {recommendation['rationale']}")
        print("        Status: NOT_EXECUTED | Human approval required")

    if decision_report["recommendations"]:
        selected = decision_report["recommendations"][0]
        print("\nHuman approval demo (no operational action will be executed)")
        print(f"  Incident: {selected['incident_id']} | Risk: {selected['risk_level']}")
        print(f"  Proposed action: {selected['recommended_action']}")
        try:
            choice = input("  Enter approve or reject (anything else skips): ").strip().casefold()
        except EOFError:
            choice = ""
        if choice in {"approve", "reject"}:
            decision = record_human_decision(selected, choice)
            audit_path = PROJECT_ROOT / "mvp" / "audit" / "audit_log.jsonl"
            audit_record = write_audit_event(decision, audit_path)
            print(
                f"  Decision recorded: {audit_record['approval_status']} "
                f"| Execution: {audit_record['execution_status']}"
            )
            print(f"  Audit log: {audit_path.relative_to(PROJECT_ROOT)}")
        else:
            print("  Approval skipped; no decision was recorded.")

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
