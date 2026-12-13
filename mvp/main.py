"""Entry point for the NEXORA AI BPI 2014 MVP workflow."""
from __future__ import annotations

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
from mvp.agents.decision_support_agent import generate_decision_support
from mvp.human_approval.approval import record_human_decision
from mvp.audit.audit_logger import write_audit_event
from mvp.config import PROJECT_ROOT


def _print_distribution(title: str, values: list[tuple[str, int]]) -> None:
    print(f"  - {title}:")
    for label, count in values:
        print(f"      {label}: {count:,}")


def main() -> None:
    print("\n=== NEXORA AI | BPI 2014 MVP Workflow ===")

    # Stage 1: Load all four source tables specified for the BPI 2014 MVP.
    incidents = load_bpi2014_incidents()
    activities = load_bpi2014_activities()
    interactions = load_bpi2014_interactions()
    changes = load_bpi2014_changes()

    print("\nBPI Challenge 2014 | Source tables")
    print(f"  - Detail_Incident: {len(incidents):,} records")
    print(f"  - Detail_Incident_Activity: {len(activities):,} records")
    print(f"  - Detail_Interaction: {len(interactions):,} records")
    print(f"  - Detail_Change: {len(changes):,} records")

    link_report = validate_incident_activity_link(incidents, activities)
    print("\nIncident-to-activity ID validation:")
    for label, value in link_report.items():
        print(f"  - {label}: {value:,}")

    # Stage 2: Descriptive analysis of all four tables.
    print("\nBPI 2014 incident and activity analysis")
    analysis = analyze_bpi2014(incidents, activities)
    print(f"  - Unique incidents analyzed: {analysis['incident_count']:,}")
    print(f"  - Priority code 1 incidents: {analysis['high_priority_incidents']:,}")
    print(f"  - Impact code 1 incidents: {analysis['high_impact_incidents']:,}")
    print(f"  - Urgency code 1 incidents: {analysis['high_urgency_incidents']:,}")
    _print_distribution("Priority distribution", analysis["priority_distribution"])
    _print_distribution("Impact distribution", analysis["impact_distribution"])
    _print_distribution("Urgency distribution", analysis["urgency_distribution"])
    _print_distribution("Top assignment groups (activity records)", analysis["top_assignment_groups"])
    _print_distribution("Top activity types", analysis["top_activity_types"])

    supporting = analyze_bpi2014_supporting_tables(interactions, changes)
    print("\nBPI 2014 interaction and change analysis")
    print(f"  - Interactions: {supporting['interaction_count']:,}")
    print(f"  - Interactions with a Related Incident value: {supporting['interactions_with_related_incident']:,}")
    print(f"  - Unique Related Incident values: {supporting['unique_related_incident_ids']:,}")
    _print_distribution("Interaction statuses", supporting["interaction_status_distribution"])
    _print_distribution("Interaction priorities", supporting["interaction_priority_distribution"])
    print(f"  - Change records: {supporting['change_count']:,}")
    _print_distribution("Change risk assessments", supporting["change_risk_assessment_distribution"])
    _print_distribution("Change types", supporting["change_type_distribution"])
    print("  - Source tables remain independent; no unsupported joins are performed.")

    # Stage 3: Transparent rule-based risk screening on incident records.
    print("\nBPI 2014 risk screening (rule-based baseline; not trained ML)")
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

    # Stage 4: Explainable recommendations.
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

    # Stage 5: Record human approval and audit; no external IT action is executed.
    if decision_report["recommendations"]:
        selected = decision_report["recommendations"][0]
        print("\nHuman approval demo (approval is recorded; no external action is executed)")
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

    print("\nMVP workflow completed using the four BPI 2014 source tables.")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        raise SystemExit(f"\nMVP workflow failed: {exc}") from exc
