"""Streamlit dashboard for the NEXORA AI BPI 2014 MVP."""
from __future__ import annotations

import os
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st


API_BASE_URL = os.getenv("NEXORA_API_URL", "http://localhost:8000").rstrip("/")
API_TIMEOUT_SECONDS = 180
EXECUTABLE_ACTIONS = {
    "Escalate for immediate human review",
    "Prioritize technical review",
}


def api_get(path: str) -> dict[str, Any]:
    """Request data from the configured NEXORA API."""
    response = requests.get(
        f"{API_BASE_URL}{path}",
        timeout=API_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Unexpected API response from {path}.")
    return payload


@st.cache_data(show_spinner=False, ttl=300)
def load_workflow() -> dict[str, Any]:
    """Load the latest workflow report from the NEXORA API."""
    return api_get("/workflow")


def load_api_records(path: str, key: str) -> list[dict[str, Any]]:
    """Load audit or queue records from the API."""
    payload = api_get(path)
    records = payload.get(key, [])
    return records if isinstance(records, list) else []


def show_distribution(title: str, values: dict[str, int]) -> None:
    """Render a consistently styled chart on the dashboard's light theme."""
    categories = list(values.keys())
    counts = [int(values[name]) for name in categories]
    figure = go.Figure(
        data=[
            go.Bar(
                x=categories,
                y=counts,
                marker={"color": "#3B82F6", "line": {"width": 0}},
                text=[f"{count:,}" for count in counts],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{x}<br>Incidents: %{y:,}<extra></extra>",
            )
        ]
    )
    figure.update_layout(
        template="plotly_white",
        height=360,
        margin={"l": 18, "r": 24, "t": 24, "b": 48},
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font={"family": "Inter, Segoe UI, sans-serif", "color": "#334155", "size": 12},
        showlegend=False,
        hoverlabel={"bgcolor": "#FFFFFF", "font": {"color": "#172B4D"}},
        xaxis={"title": None, "showgrid": False, "linecolor": "#CBD5E1", "tickfont": {"color": "#475569"}},
        yaxis={"title": None, "rangemode": "tozero", "gridcolor": "#E8EEF5", "zerolinecolor": "#CBD5E1", "tickfont": {"color": "#64748B"}},
        bargap=0.38,
    )
    st.subheader(title)
    # Each chart title is unique within the dashboard, so Streamlit can
    # assign a stable, distinct element ID even when chart data overlaps.
    chart_key = "distribution_" + "_".join(
        part.lower() for part in title.split() if part.isalnum()
    )
    st.plotly_chart(
        figure,
        use_container_width=True,
        config={"displayModeBar": False, "responsive": True},
        key=chart_key,
    )


def render_overview(workflow: dict[str, Any]) -> None:
    analysis = workflow["analysis"]
    supporting = workflow["supporting_analysis"]
    risk = workflow["risk_report"]
    anomaly = workflow["anomaly_report"]

    st.header("Executive Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Incidents", f"{analysis['incident_count']:,}")
    c2.metric("Activities", f"{workflow['activities_count']:,}")
    c3.metric("Interactions", f"{supporting['interaction_count']:,}")
    c4.metric("Changes", f"{supporting['change_count']:,}")

    c5, c6, c7 = st.columns(3)
    c5.metric("Critical incidents", f"{risk['risk_distribution']['CRITICAL']:,}")
    c6.metric("High-risk incidents", f"{risk['risk_distribution']['HIGH']:,}")
    c7.metric("Anomalies flagged", f"{anomaly['anomaly_count']:,}")

    st.caption(
        f"Workflow status: {workflow['workflow_status']} · "
        f"Python stages: {len(workflow['completed_stages'])} · "
        f"LangGraph nodes: {len(workflow.get('completed_graph_nodes', []))}"
    )
    llm = workflow.get("llm_integration", {})
    st.write(f"**LLM explanation integration:** {llm.get('status', 'NOT_RUN')}")
    if llm.get("error"):
        st.warning(f"LLM unavailable; deterministic explanations are shown. {llm['error']}")
    st.write("**Completed stages**")
    st.write(" → ".join(workflow["completed_stages"]))

    st.subheader("Data quality — incident/activity link")
    st.json(workflow["link_report"])

    left, right = st.columns(2)
    with left:
        show_distribution("Incident priority distribution", dict(analysis["priority_distribution"]))
    with right:
        show_distribution("Rule-based risk distribution", risk["risk_distribution"])

    st.info(
        "Risk levels come from explainable rules. Isolation Forest flags unusual "
        "patterns; anomaly scores are not probabilities and do not predict SLA breaches."
    )


def render_risk(workflow: dict[str, Any]) -> None:
    st.header("Incident Risk Distribution")
    risk = workflow["risk_report"]
    show_distribution("Risk levels", risk["risk_distribution"])
    st.caption(risk["threshold_note"])
    st.caption(risk["method_note"])

    records = risk["top_risk_incidents"]
    if records:
        st.subheader("Highest-priority cases")
        st.dataframe(pd.DataFrame(records), use_container_width=True, hide_index=True)


def render_anomalies(workflow: dict[str, Any]) -> None:
    st.header("ML Anomaly Detection")
    report = workflow["anomaly_report"]
    a, b, c = st.columns(3)
    a.metric("Assessed", f"{report['total_assessed']:,}")
    b.metric("Flagged anomalies", f"{report['anomaly_count']:,}")
    c.metric("Anomaly rate", f"{report['anomaly_rate']:.2%}")

    st.write("**Model:** Isolation Forest (unsupervised)")
    st.write("**Features:** " + ", ".join(report["features_used"]))
    st.write("**Contamination setting:** " + str(report["contamination_setting"]))
    st.caption(report["method_note"])

    if report["top_anomalies"]:
        st.subheader("Top anomaly candidates")
        st.dataframe(
            pd.DataFrame(report["top_anomalies"]),
            use_container_width=True,
            hide_index=True,
        )


def render_recommendations(workflow: dict[str, Any]) -> None:
    st.header("Recommendations & Human Approval")
    report = workflow["decision_report"]
    recommendations = report["recommendations"]
    st.caption(report["method_note"])

    if not recommendations:
        st.info("No recommendations are available.")
        return

    labels = [
        f"{item['incident_id']} · {item['risk_level']} · {item['recommended_action']}"
        for item in recommendations
    ]
    selected_index = st.selectbox(
        "Select an incident recommendation",
        range(len(recommendations)),
        format_func=lambda index: labels[index],
    )
    item = recommendations[selected_index]

    st.subheader(f"Incident {item['incident_id']}")
    st.write(f"**Risk level:** {item['risk_level']}")
    st.write(f"**Recommended action:** {item['recommended_action']}")
    st.write(f"**Rule-based rationale:** {item['rationale']}")
    llm_status = workflow.get("llm_integration", {}).get("status", "NOT_RUN")
    if llm_status == "SUCCESS":
        st.write(f"**LLM explanation:** {item.get('ai_explanation', item['rationale'])}")
    else:
        st.write(f"**Deterministic explanation (LLM unavailable):** {item.get('ai_explanation', item['rationale'])}")
        st.caption("This explanation is generated from the rule-based evidence; no LLM response was produced.")
    st.caption("The LLM explains supplied evidence only; it cannot change risk levels or execute actions.")
    st.write("**Evidence:**")
    if item["evidence"]:
        for evidence in item["evidence"]:
            st.write(f"- {evidence}")
    else:
        st.write("- No configured evidence details.")

    reviewer = st.text_input("Reviewer", value="local_operator", key="reviewer_name")
    can_execute = item["recommended_action"] in EXECUTABLE_ACTIONS
    if not can_execute:
        st.warning(
            "This recommendation can be reviewed and rejected, but it is not "
            "in the MVP action allowlist and cannot be queued for execution."
        )

    approve_col, reject_col = st.columns(2)
    with approve_col:
        if st.button(
            "Approve and queue action",
            type="primary",
            disabled=not can_execute,
            use_container_width=True,
        ):
            try:
                response = requests.post(
                    f"{API_BASE_URL}/decisions/{item['incident_id']}",
                    json={"decision": "approve", "reviewer": reviewer.strip() or "dashboard_operator"},
                    timeout=API_TIMEOUT_SECONDS,
                )
                response.raise_for_status()
                result = response.json()
                action = result.get("action") or {}
                if action.get("duplicate"):
                    st.success("Approval recorded. Existing queue task found; duplicate prevented.")
                elif action.get("execution_status") == "FAILED":
                    st.error(f"Approval recorded, but the action was not queued: {action.get('error', 'Unknown error')}")
                else:
                    st.success("Approval recorded and action submitted to the API's local escalation queue.")
            except requests.RequestException as exc:
                st.error(f"Could not submit approval to NEXORA API: {exc}")
            st.rerun()

    with reject_col:
        if st.button("Reject recommendation", use_container_width=True):
            try:
                response = requests.post(
                    f"{API_BASE_URL}/decisions/{item['incident_id']}",
                    json={"decision": "reject", "reviewer": reviewer.strip() or "dashboard_operator"},
                    timeout=API_TIMEOUT_SECONDS,
                )
                response.raise_for_status()
                st.success("Rejection recorded by the NEXORA API. No action was executed.")
            except requests.RequestException as exc:
                st.error(f"Could not submit rejection to NEXORA API: {exc}")
            st.rerun()


def render_audit_and_queue() -> None:
    st.header("Action Queue & Audit Log")
    try:
        queue_records = load_api_records("/queue", "items")
        audit_records = load_api_records("/audit", "events")
    except requests.RequestException as exc:
        st.error(f"Could not load audit history or action queue from the API: {exc}")
        return

    q1, q2 = st.columns(2)
    q1.metric("Local queued tasks", len(queue_records))
    q2.metric("Audit events", len(audit_records))

    st.subheader("Local escalation queue")
    if queue_records:
        st.dataframe(pd.DataFrame(queue_records), use_container_width=True, hide_index=True)
    else:
        st.info("The local escalation queue is empty.")

    st.subheader("Audit history")
    if audit_records:
        st.dataframe(
            pd.DataFrame(audit_records[::-1]),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No audit events have been recorded yet.")

    st.caption(
        "Actions are stored locally only. This dashboard does not connect to or "
        "modify an external ITSM platform."
    )


def apply_professional_theme() -> None:
    """Apply a clean, report-style visual theme without changing MVP logic."""
    st.markdown(
        """
        <style>
        :root {
            --nx-ink: #172B4D;
            --nx-muted: #64748B;
            --nx-blue: #2563EB;
            --nx-teal: #0F766E;
            --nx-border: #E2E8F0;
            --nx-surface: #FFFFFF;
            --nx-canvas: #F3F6FB;
        }
        .stApp { background: var(--nx-canvas); color: var(--nx-ink); }
        [data-testid="stHeader"] { background: rgba(243,246,251,.92); }
        [data-testid="stSidebar"] {
            background: #10233F;
            border-right: 1px solid #203B5F;
        }
        [data-testid="stSidebar"] * { color: #EAF1FA !important; }
        [data-testid="stSidebar"] [data-testid="stButton"] button {
            background: #1D426B;
            border: 1px solid #42658B;
            color: #FFFFFF !important;
            border-radius: 10px;
        }
        [data-testid="stSidebar"] [data-testid="stButton"] button:hover {
            background: #285783;
            border-color: #70A5D5;
        }
        h1, h2, h3, h4 { color: var(--nx-ink) !important; letter-spacing: -.02em; }
        p, label, [data-testid="stCaptionContainer"] { color: var(--nx-muted); }
        [data-testid="stMetric"] {
            background: var(--nx-surface);
            border: 1px solid var(--nx-border);
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 3px 12px rgba(23,43,77,.045);
        }
        [data-testid="stMetricLabel"] { color: #64748B !important; font-weight: 600; }
        [data-testid="stMetricValue"] { color: var(--nx-ink) !important; font-weight: 750; }
        [data-testid="stTabs"] [role="tablist"] {
            gap: 8px;
            border-bottom: 1px solid var(--nx-border);
        }
        [data-testid="stTabs"] button[role="tab"] {
            color: #52647D;
            border-radius: 9px 9px 0 0;
            padding: 12px 14px;
            font-weight: 650;
        }
        [data-testid="stTabs"] button[aria-selected="true"] {
            color: var(--nx-blue) !important;
            background: #E8F0FF;
            border-bottom: 3px solid var(--nx-blue);
        }
        [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] {
            scroll-margin-top: 1rem;
        }
        div[data-testid="stDataFrame"], div[data-testid="stTable"] {
            border: 1px solid var(--nx-border);
            border-radius: 12px;
            overflow: hidden;
        }
        [data-testid="stAlert"] { border-radius: 12px; }
        [data-testid="stButton"] button {
            border-radius: 10px;
            font-weight: 650;
            min-height: 42px;
        }
        [data-testid="stTextInput"] input, [data-testid="stSelectbox"] div[data-baseweb="select"] {
            border-radius: 9px;
        }
        .nx-hero {
            background: linear-gradient(115deg, #10233F 0%, #174A70 58%, #0F766E 100%);
            padding: 26px 30px;
            border-radius: 18px;
            margin: 4px 0 22px 0;
            color: #FFFFFF;
            box-shadow: 0 10px 26px rgba(16,35,63,.16);
        }
        .nx-hero h1 { color: #FFFFFF !important; margin: 0 0 6px 0; font-size: 2.05rem; }
        .nx-hero p { color: #DCEAF7 !important; margin: 0; font-size: .98rem; }
        .nx-kicker {
            color: #9FE7D8;
            text-transform: uppercase;
            font-size: .72rem;
            font-weight: 750;
            letter-spacing: .13em;
            margin-bottom: 8px;
        }
        .nx-section-note {
            color: #64748B;
            font-size: .9rem;
            margin-top: -8px;
            margin-bottom: 18px;
        }
        @media (max-width: 700px) {
            .nx-hero { padding: 20px; }
            .nx-hero h1 { font-size: 1.6rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(
        page_title="NEXORA AI | Operations Intelligence",
        page_icon="🧭",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_professional_theme()
    st.markdown(
        """
        <div class="nx-hero">
            <div class="nx-kicker">IT OPERATIONS INTELLIGENCE · MVP</div>
            <h1>NEXORA AI</h1>
            <p>Risk monitoring, anomaly insights and human-approved operational decisions</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.header("MVP Controls")
        st.write("Data source: BPI Challenge 2014")
        st.caption(f"API: {API_BASE_URL}")
        if st.button("Refresh analysis", use_container_width=True):
            load_workflow.clear()
            st.rerun()
        st.caption("Workflow reports are cached for 5 minutes. Approval and audit actions are sent to the API.")

    try:
        with st.spinner("Running the NEXORA AI workflow..."):
            workflow = load_workflow()
    except Exception as exc:
        st.error(f"The MVP workflow could not be completed: {exc}")
        st.info(
            f"Check that the NEXORA API is running and reachable at {API_BASE_URL}. "
            "For a local setup, start it with: uvicorn mvp.api:app --host 0.0.0.0 --port 8000"
        )
        st.stop()

    tabs = st.tabs(
        [
            "Executive Overview",
            "Risk Detection",
            "ML Anomalies",
            "Recommendations & Approval",
            "Audit & Action Queue",
        ]
    )
    with tabs[0]:
        render_overview(workflow)
    with tabs[1]:
        render_risk(workflow)
    with tabs[2]:
        render_anomalies(workflow)
    with tabs[3]:
        render_recommendations(workflow)
    with tabs[4]:
        render_audit_and_queue()


if __name__ == "__main__":
    main()
