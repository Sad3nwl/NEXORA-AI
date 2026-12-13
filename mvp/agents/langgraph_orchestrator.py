"""LangGraph orchestration wrapper for the NEXORA AI MVP."""
from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from mvp.agents.orchestrator_agent import run_mvp_workflow
from mvp.agents.llm_explanation_agent import explain_recommendations


class MVPState(TypedDict, total=False):
    workflow: dict[str, Any]
    workflow_error: str
    llm_status: str
    llm_model: str | None
    llm_error: str
    completed_graph_nodes: list[str]


def _analysis_node(_: MVPState) -> MVPState:
    try:
        workflow = run_mvp_workflow()
        return {
            "workflow": workflow,
            "completed_graph_nodes": ["run_existing_mvp_pipeline"],
        }
    except Exception as exc:
        return {"workflow_error": f"{type(exc).__name__}: {exc}"}


def _llm_explanation_node(state: MVPState) -> MVPState:
    workflow = state["workflow"]
    result = explain_recommendations(
        workflow["decision_report"].get("recommendations", [])
    )
    explanations = {
        item["incident_id"]: item for item in result.get("explanations", [])
    }
    for recommendation in workflow["decision_report"].get("recommendations", []):
        explanation = explanations.get(str(recommendation.get("incident_id", "")))
        if explanation:
            recommendation["ai_explanation"] = explanation["explanation"]
            recommendation["ai_evidence_summary"] = explanation["evidence_summary"]
            recommendation["ai_next_step"] = explanation["next_step"]
        else:
            recommendation["ai_explanation"] = recommendation.get("rationale", "")

    nodes = list(state.get("completed_graph_nodes", []))
    nodes.append("evidence_grounded_llm_explanations")
    return {
        "workflow": workflow,
        "llm_status": result["status"],
        "llm_model": result.get("model"),
        "llm_error": result.get("error", ""),
        "completed_graph_nodes": nodes,
    }


def _route_after_analysis(state: MVPState) -> str:
    return "failed" if state.get("workflow_error") else "explain"


def _build_graph():
    graph = StateGraph(MVPState)
    graph.add_node("analysis", _analysis_node)
    graph.add_node("explain", _llm_explanation_node)
    graph.add_edge(START, "analysis")
    graph.add_conditional_edges(
        "analysis",
        _route_after_analysis,
        {"failed": END, "explain": "explain"},
    )
    graph.add_edge("explain", END)
    return graph.compile()


_MVP_GRAPH = _build_graph()


def run_langgraph_workflow() -> dict[str, Any]:
    """Run the MVP through LangGraph and return a dashboard-friendly result."""
    state = _MVP_GRAPH.invoke({})
    if state.get("workflow_error"):
        raise RuntimeError(f"LangGraph workflow failed: {state['workflow_error']}")
    workflow = state["workflow"]
    workflow["llm_integration"] = {
        "status": state.get("llm_status", "NOT_RUN"),
        "model": state.get("llm_model"),
        "error": state.get("llm_error", ""),
    }
    workflow["completed_graph_nodes"] = state.get("completed_graph_nodes", [])
    return workflow
