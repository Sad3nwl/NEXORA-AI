"""Command-line entry point for the NEXORA AI BPI 2014 MVP."""
from __future__ import annotations

from mvp.agents.orchestrator_agent import (
    OrchestrationError,
    run_mvp_workflow,
)
from mvp.human_approval.approval import record_human_decision
from mvp.audit.audit_logger import write_audit_event
from mvp.actions.action_executor import execute_approved_action
from mvp.config import PROJECT_ROOT


def _print_distribution(title: str, values: list[tuple[str, int]]) -> None:
    print(f"  - {title}:")
    for label, count in values:
        print(f"      {label}: {count:,}")


def main() -> None:
    print("\n=== NEXORA AI | BPI 2014 MVP Workflow ===")

    workflow = run_mvp_workflow()
    incidents = workflow["incidents"]
    activities = workflow["activities"]
    interactions = workflow["interactions"]
    changes = workflow["changes"]
    link_report = workflow["link_report"]
    analysis = workflow["analysis"]
    supporting = workflow["supporting_analysis"]
    risk_report = workflow["risk_report"]
    anomaly_report = workflow["anomaly_report"]
    decision_report = workflow["decision_report"]

    print("\nBPI Challenge 2014 | Source tables")
    print(f"  - Detail_Incident: {len(incidents):,} records")
    print(f"  - Detail_Incident_Activity: {len(activities):,} records")
    print(f"  - Detail_Interaction: {len(interactions):,} records")
    print(f"  - Detail_Change: {len(changes):,} records")

    print("\nIncident-to-activity ID validation:")
    for label, value in link_report.items():
        print(f"  - {label}: {value:,}")

    print("\nBPI 2014 incident and activity analysis")
    print(f"  - Unique incidents analyzed: {analysis['incident_count']:,}")
    print(f"  - Priority code 1 incidents: {analysis['high_priority_incidents']:,}")
    print(f"  - Impact code 1 incidents: {analysis['high_impact_incidents']:,}")
    print(f"  - Urgency code 1 incidents: {analysis['high_urgency_incidents']:,}")
    _print_distribution("Priority distribution", analysis["priority_distribution"])
    _print_distribution("Impact distribution", analysis["impact_distribution"])
    _print_distribution("Urgency distribution", analysis["urgency_distribution"])
    _print_distribution("Top assignment groups (activity records)", analysis["top_assignment_groups"])
    _print_distribution("Top activity types", analysis["top_activity_types"])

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

    print("\nBPI 2014 risk screening (rule-based baseline)")
    print(f"  - Incidents assessed: {risk_report['total_assessed']:,}")
    print("  - Risk distribution:")
    for level, count in risk_report["risk_distribution"].items():
        print(f"      {level}: {count:,}")
    print(f"  - Reassignment 95th-percentile threshold: {risk_report['reassignment_95th_percentile']}")
    print("  - Top rule-based risk cases:")
    for item in risk_report["top_risk_incidents"][:5]:
        reasons = "; ".join(item["evidence"])
        print(f"      {item['incident_id']} | {item['risk_level']} | {reasons}")

    print("\nBPI 2014 anomaly detection (Isolation Forest | unsupervised ML)")
    print(f"  - Incidents assessed: {anomaly_report['total_assessed']:,}")
    print(f"  - Anomalies flagged: {anomaly_report['anomaly_count']:,}")
    print(f"  - Normal-pattern records: {anomaly_report['normal_count']:,}")
    print(f"  - Anomaly rate: {anomaly_report['anomaly_rate']:.2%}")
    print(f"  - Features used: {', '.join(anomaly_report['features_used'])}")
    print("  - Highest anomaly-score cases:")
    for item in anomaly_report["top_anomalies"][:5]:
        print(
            f"      {item['incident_id']} | anomaly={item['is_anomaly']} | "
            f"score={item['anomaly_score']:.6f}"
        )
    print("  - Anomaly scores are not probabilities or SLA-breach predictions.")

    print("\nDecision Support recommendations (human approval required)")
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
        print("\nHuman approval demo (approved actions enter a local escalation queue)")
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
            print(f"  Decision recorded: {audit_record['approval_status']}")
            if audit_record["approval_status"] == "APPROVED":
                queue_path = PROJECT_ROOT / "mvp" / "actions" / "escalation_queue.jsonl"
                try:
                    action_record = execute_approved_action(audit_record, queue_path)
                    action_audit = write_audit_event(
                        {"event_type": "ACTION_EXECUTION", **action_record},
                        audit_path,
                    )
                    duplicate_note = " (existing task; duplicate prevented)" if action_record.get("duplicate") else ""
                    print(
                        f"  Action status: {action_audit['execution_status']}"
                        f"{duplicate_note}"
                    )
                    print(f"  Local action queue: {queue_path.relative_to(PROJECT_ROOT)}")
                except (OSError, ValueError, PermissionError) as exc:
                    failure_event = write_audit_event(
                        {
                            "event_type": "ACTION_EXECUTION",
                            "incident_id": audit_record["incident_id"],
                            "approval_status": "APPROVED",
                            "execution_status": "FAILED",
                            "error": str(exc),
                            "external_system_modified": False,
                        },
                        audit_path,
                    )
                    print(f"  Action execution failed safely: {failure_event['error']}")
            else:
                print("  Action not executed because the decision was rejected.")
            print(f"  Audit log: {audit_path.relative_to(PROJECT_ROOT)}")
        else:
            print("  Approval skipped; no decision was recorded.")

    print("\nMVP workflow completed using the four BPI 2014 source tables.")
    print(f"Orchestrator stages completed: {len(workflow['completed_stages'])}")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, RuntimeError, OrchestrationError) as exc:
        raise SystemExit(f"\nMVP workflow failed: {exc}") from exc
