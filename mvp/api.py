"""FastAPI endpoints for the NEXORA AI MVP."""
from __future__ import annotations

import json
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from mvp.actions.action_executor import execute_approved_action
from mvp.agents.langgraph_orchestrator import run_langgraph_workflow
from mvp.audit.audit_logger import write_audit_event
from mvp.config import PROJECT_ROOT
from mvp.database import read_audit_events
from mvp.human_approval.approval import record_human_decision

AUDIT_PATH = PROJECT_ROOT / "mvp" / "audit" / "audit_log.jsonl"
QUEUE_PATH = PROJECT_ROOT / "mvp" / "actions" / "escalation_queue.jsonl"

app = FastAPI(
    title="NEXORA AI API",
    description="BPI 2014 IT operations risk and human-approved decision support MVP.",
    version="0.2.0",
)


class DecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    reviewer: str = Field(default="api_operator", min_length=1, max_length=100)


@app.get("/health")
def health():
    return {"status": "ok", "service": "NEXORA AI API"}


@app.get("/workflow")
def get_workflow():
    try:
        result = run_langgraph_workflow()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Workflow failed: {exc}") from exc

    return {
        "workflow_status": result["workflow_status"],
        "analysis": {
            "incident_count": result["analysis"]["incident_count"],
            "priority_distribution": result["analysis"]["priority_distribution"],
        },
        "activities_count": len(result["activities"]),
        "supporting_analysis": result["supporting_analysis"],
        "link_report": result["link_report"],
        "risk_report": result["risk_report"],
        "anomaly_report": result["anomaly_report"],
        "decision_report": result["decision_report"],
        "completed_stages": result.get("completed_stages", []),
        "llm_integration": result.get("llm_integration", {}),
        "completed_graph_nodes": result.get("completed_graph_nodes", []),
    }


@app.get("/audit")
def get_audit_log():
    # Prefer PostgreSQL when DATABASE_URL is configured; otherwise read JSONL.
    records = read_audit_events()
    if records is None:
        records = []
        if AUDIT_PATH.exists():
            with AUDIT_PATH.open("r", encoding="utf-8") as file:
                for line in file:
                    if line.strip():
                        try:
                            item = json.loads(line)
                            if isinstance(item, dict):
                                records.append(item)
                        except ValueError:
                            continue
    return {"count": len(records), "events": records}


@app.get("/queue")
def get_action_queue():
    records = []
    if QUEUE_PATH.exists():
        with QUEUE_PATH.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    try:
                        item = json.loads(line)
                        if isinstance(item, dict):
                            records.append(item)
                    except ValueError:
                        continue
    return {"count": len(records), "items": records}


@app.post("/decisions/{incident_id}")
def submit_decision(incident_id: str, request: DecisionRequest):
    try:
        workflow = run_langgraph_workflow()
        recommendation = next(
            (
                item for item in workflow["decision_report"]["recommendations"]
                if str(item.get("incident_id")) == incident_id
            ),
            None,
        )
        if recommendation is None:
            raise HTTPException(status_code=404, detail="Incident recommendation not found.")

        decision = record_human_decision(
            recommendation, request.decision, request.reviewer
        )
        audited_decision = write_audit_event(decision, AUDIT_PATH)
        action_result = None
        if audited_decision["approval_status"] == "APPROVED":
            try:
                action_result = execute_approved_action(audited_decision, QUEUE_PATH)
                write_audit_event(
                    {"event_type": "ACTION_EXECUTION", **action_result}, AUDIT_PATH
                )
            except (OSError, ValueError, PermissionError) as exc:
                action_result = {
                    "execution_status": "FAILED",
                    "error": str(exc),
                    "external_system_modified": False,
                }
                write_audit_event(
                    {
                        "event_type": "ACTION_EXECUTION",
                        "incident_id": incident_id,
                        "approval_status": "APPROVED",
                        **action_result,
                    },
                    AUDIT_PATH,
                )
        return {"decision": audited_decision, "action": action_result}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Decision processing failed: {exc}") from exc
