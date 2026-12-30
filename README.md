# NEXORA AI
### Multi-Agent Decision Support for IT Operations Risk

<p align="center">
  <strong>Analyze Incidents · Detect Risk · Explain Evidence · Keep Humans in Control</strong>
</p>

NEXORA AI is an academic multi-agent decision-support MVP for analyzing IT service-management data, identifying operational risk signals, detecting unusual incident patterns, and producing evidence-based recommendations for human review.

> **Scope note:** The current MVP runs on historical BPI Challenge 2014 data. A live connection to a company's monitoring platform (such as Zabbix or PRTG) is a future integration, not an implemented feature. Do not upload confidential company data or credentials to this public repository.

---

## Contents

- [Project Overview](#project-overview)
- [Implemented MVP Workflow](#implemented-mvp-workflow)
- [Multi-Agent Components](#multi-agent-components)
- [Data Sources](#data-sources)
- [Analytics and ML](#analytics-and-ml)
- [Human Approval, Audit, and Actions](#human-approval-audit-and-actions)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Setup and Execution](#setup-and-execution)
- [Testing and Evidence](#testing-and-evidence)
- [Implementation Status](#implementation-status)
- [Known Limitations and Future Work](#known-limitations-and-future-work)
- [Team](#team)

## Project Overview

IT operations teams need to prioritize incidents, understand recurring patterns, and make decisions using traceable evidence. NEXORA AI provides a prototype workflow that analyzes historical service-management records and organizes the results into risk assessments, anomaly flags, recommendations, human decisions, and audit records.

The current implementation is a working academic MVP—not a production monitoring connector or an autonomous IT remediation platform.

## Implemented MVP Workflow

The following workflow is implemented in the repository:

1. **Load and validate data:** Load the four BPI Challenge 2014 CSV tables and validate required columns and incident/activity identifiers.
2. **Analyze records:** Summarize incidents, activities, interactions, and changes. The source tables are analyzed independently; unsupported joins are avoided.
3. **Screen operational risk:** Apply transparent, rule-based risk screening to incident records.
4. **Detect anomalies:** Apply an unsupervised Isolation Forest baseline to selected incident attributes.
5. **Generate recommendations:** Produce evidence-based decision-support recommendations.
6. **Explain findings:** Use an optional LLM explanation component to explain existing recommendations using supplied evidence; deterministic fallback is available if the LLM service is unavailable.
7. **Request human decision:** Record an operator's approval or rejection.
8. **Audit events:** Persist decision and action events in PostgreSQL when configured, with a local append-only JSONL fallback.
9. **Handle approved actions:** Check approval and an action allowlist, then add an approved escalation task to a local JSONL queue. Duplicate incident/action requests are deduplicated.
10. **Present results:** Expose the workflow through a FastAPI backend and a Streamlit dashboard.

The LangGraph orchestrator runs the workflow as a graph and retains stage-level failure context. The human-approval step remains explicit; an LLM explanation cannot change risk levels, approve a decision, select a different executable action, or execute actions.

## Multi-Agent Components

The following components exist in `mvp/agents/`:

| Component | Implemented responsibility |
|---|---|
| Orchestrator Agent | Coordinates the Python MVP workflow. |
| Data Analysis Agent | Summarizes incident and supporting-table data. |
| Risk Detection Agent | Applies explainable, rule-based incident risk screening. |
| Anomaly Detection Agent | Uses Isolation Forest to flag unusual incident patterns. |
| Decision Support Agent | Generates recommendations with supporting evidence. |
| LLM Explanation Agent | Optionally explains existing recommendations; it does not make approval or execution decisions. |
| LangGraph Orchestrator | Wraps and coordinates the workflow as a graph with stage tracking. |

These are implemented software components in the MVP. They should not be confused with separately trained autonomous AI models; risk screening is rule-based and anomaly detection is unsupervised ML.

## Data Sources

### BPI Challenge 2014 — current MVP input

The current end-to-end MVP workflow uses four BPI Challenge 2014 CSV tables:

| File | Records in the documented run | Purpose |
|---|---:|---|
| `data/Detail_Incident.csv` | 46,606 | Incident records |
| `data/Detail_Incident_Activity (1).csv` | 466,737 | Incident activity records |
| `data/Detail_Interaction.csv` | 147,004 | Service interactions |
| `data/Detail_Change.csv` | 30,273 | Change-management records |

The workflow validates the incident/activity relationship and analyzes the interaction and change tables separately. It does not merge all tables into one dataset or assume unsupported relationships.

### BPI Challenge 2013 — separate historical source

The repository also includes three compressed BPI Challenge 2013 XES event logs under `data/bpi2013/`:

| Event log | Traces / cases | Events |
|---|---:|---:|
| Incidents | 7,554 | 65,533 |
| Open problems | 819 | 2,351 |
| Closed problems | 1,487 | 6,660 |
| **Total** | **9,860** | **74,544** |

The BPI 2013 logs are a separate historical source. They are not combined with BPI 2014 records, and they are not the input to the current BPI 2014 MVP workflow. The repository includes scripts for data preparation and XES inspection.

## Analytics and ML

- **Rule-based risk screening:** Assigns CRITICAL, HIGH, MEDIUM, and LOW risk levels using explicit incident evidence and configured rules.
- **Anomaly detection:** Isolation Forest is used as an unsupervised baseline. In the latest recorded deployed API response, 2,341 records were flagged as anomalies (approximately 5.00% of 46,809 assessed rows; contamination setting: 0.05).
- **Decision support:** Generates 10 recommendations in the recorded deployed workflow response.
- **LLM explanations:** The optional Ollama integration supports local Ollama and direct Ollama Cloud API requests. The latest recorded Cloud request using `gemma4:31b` returned HTTP 402 (Payment Required), so the workflow used deterministic fallback explanations. Cloud availability is therefore implemented but not confirmed as successfully usable under the tested account's current billing/usage allowance.

**Interpretation limits:** Risk levels are rule-based screening outputs, not validated probabilities of future incidents. Isolation Forest flags unusual records; its scores are not probabilities, ground-truth anomaly labels, or SLA-breach predictions. No supervised SLA-breach prediction model or predictive accuracy claim is made.

## Human Approval, Audit, and Actions

- Human approval/rejection is implemented in `mvp/human_approval/`.
- Audit logging is implemented in `mvp/audit/`.
- PostgreSQL persistence is supported when `DATABASE_URL` is configured.
- A local JSONL audit log is used when no database is configured.
- Approved, allowlisted actions are written to a local JSONL escalation queue.
- The queue is a local record for follow-up; it does **not** create a ticket in an external ITSM platform or change a production system.
- Action outcomes and decisions are recorded in the audit trail.

## Technology Stack

| Layer | Technologies |
|---|---|
| Language | Python 3.11 |
| Data processing | Pandas, NumPy |
| Machine learning | Scikit-learn (Isolation Forest) |
| Agent workflow | LangGraph |
| Optional LLM explanations | Ollama local or Ollama Cloud API (`gemma4:31b` configured in the recorded deployment), with deterministic fallback |
| Backend API | FastAPI, Uvicorn |
| Dashboard | Streamlit, Plotly |
| Persistence | PostgreSQL via SQLAlchemy; JSONL fallback |
| Testing | Python test modules; pytest is included in dependencies |

## Repository Structure

```text
NEXORA-AI/
├── .DOCS/                     # Project proposal and presentation
├── data/
│   ├── bpi2013/                # Historical BPI 2013 XES logs
│   ├── Detail_Incident.csv
│   ├── Detail_Incident_Activity (1).csv
│   ├── Detail_Interaction.csv
│   └── Detail_Change.csv
├── scripts/
│   ├── inspect_xes.py
│   └── prepare_data.py
├── mvp/
│   ├── agents/                 # Analysis, risk, anomaly, decision, LLM, orchestration
│   ├── actions/                # Allowlisted local action queue
│   ├── audit/                  # Audit logger
│   ├── human_approval/         # Human decision handling
│   ├── services/               # Data loading and validation
│   ├── tests/                  # MVP test modules
│   ├── api.py                  # FastAPI application
│   ├── dashboard.py            # Streamlit dashboard
│   ├── database.py             # Optional PostgreSQL persistence
│   ├── main.py                 # CLI workflow entry point
│   └── README.md               # MVP implementation notes
├── requirements.txt
└── README.md
```

## Ollama Cloud configuration

The optional evidence-grounded explanation layer supports direct Ollama Cloud API
access without installing Ollama on the application host.

Configure these environment variables in Render (or your local `.env` file):

- `OLLAMA_API_KEY`: API key created from your Ollama account. Keep it secret and
  never commit it to Git.
- `OLLAMA_MODEL`: optional model override. The cloud default is `gemma4:31b`.
- `OLLAMA_TIMEOUT_SECONDS`: optional request timeout (default: `120`).

When `OLLAMA_API_KEY` is present, the application uses
`https://ollama.com/api/chat` and sends the key as a Bearer token. Without the
key, it retains the existing local Ollama configuration
(`http://localhost:11434`, model `qwen2.5:3b` by default). Any connection or
response error continues to use deterministic fallback explanations.

The LLM only explains existing rule-based recommendations; it does not set risk
levels, approve decisions, or execute actions. Cloud usage may incur account
charges or be subject to plan limits.

### Recorded deployment check (30 December 2026)

The deployed FastAPI `/health` endpoint returned HTTP 200, and `/workflow`
returned `workflow_status: COMPLETED`. The Cloud integration was selected with
`model: gemma4:31b`, but the LLM request returned
`HTTPError: HTTP Error 402: Payment Required`. The application therefore used
its deterministic fallback for recommendation explanations. This confirms that
the workflow's fallback path completed; it does **not** demonstrate a successful
paid Ollama Cloud inference. Check the Ollama account's plan, billing, and usage
allowance before expecting Cloud-generated explanations. Never put the API key
in this README, source control, screenshots, or issue reports.

## Setup and Execution

### Requirements

- Python 3.11 recommended.
- Git.
- BPI data files included in the repository.
- PostgreSQL is optional; set `DATABASE_URL` only if database persistence is required.
- LLM explanations are optional. For local inference, install Ollama and pull the configured local model. For direct Cloud inference, set `OLLAMA_API_KEY` securely and configure `OLLAMA_MODEL` (the Cloud default is `gemma4:31b`). Cloud requests may require an eligible plan or available usage/billing allowance; deterministic fallback remains available.

### Clone and install

```bash
git clone https://github.com/Sad3nwl/NEXORA-AI.git
cd NEXORA-AI
py -3.11 -m venv .venv
```

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS / Linux:**

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Prepare data (if needed)

```bash
python scripts/prepare_data.py
```

### Run the CLI workflow

```bash
python -m mvp.main
```

### Run the API

```bash
python -m uvicorn mvp.api:app --reload
```

The API provides `/health`, `/workflow`, `/audit`, `/queue`, and `/decisions/{incident_id}` endpoints.

### Run the dashboard

Start the API in one terminal, then run the dashboard from the repository root in another terminal:

```bash
python -m streamlit run mvp/dashboard.py
```

The dashboard uses `NEXORA_API_URL` if set; otherwise it connects to `http://localhost:8000`.

### Run tests

```bash
python -m unittest discover -s mvp/tests -v
```

A submitted terminal record documents **24 passing tests**. Two additional test modules are present in the repository, but were not included in that recorded 24-test run; rerun the test command against the submitted version to verify the complete current suite.

## Testing and Evidence

The documented BPI 2014 workflow run reported:

- 46,606 unique incident IDs were reported by the analysis summary; the risk and anomaly screening response assessed 46,809 incident rows.
- Risk distribution in the latest deployed API response: 3 CRITICAL, 697 HIGH, 4,387 MEDIUM, and 41,722 LOW (total: 46,809 assessed rows).
- 2,341 Isolation Forest anomalies flagged (approximately 5.00%; contamination setting: 0.05).
- 10 recommendations generated, each requiring human approval.
- The response reported `workflow_status: COMPLETED` and 10 completed pipeline stages.
- LLM integration status: `ERROR_FALLBACK`; model `gemma4:31b`; HTTP 402 Payment Required from the Cloud request.

These are outputs from the documented dataset run, not claims of predictive accuracy or ground-truth model validation. Refer to the project results report for the recorded run output, test evidence, and limitations.

## Implementation Status

Legend: **[x]** implemented in the repository; **[ ]** not yet implemented or not verified as complete.

### Implemented in the current MVP

- [x] BPI Challenge 2014 data loading and required-column validation.
- [x] Incident/activity identifier validation and independent supporting-table analysis.
- [x] Data analysis and summary statistics.
- [x] Rule-based incident risk screening.
- [x] Isolation Forest anomaly detection baseline.
- [x] Decision-support recommendations with evidence.
- [x] Orchestrator and LangGraph workflow coordination.
- [x] Optional LLM-based explanation with deterministic fallback.
- [x] Human approval and rejection handling.
- [x] Audit logging with JSONL fallback.
- [x] Optional PostgreSQL persistence for audit events.
- [x] Allowlisted local action execution queue and duplicate-request protection.
- [x] FastAPI backend endpoints.
- [x] Streamlit dashboard and approval interface.
- [x] Unit/integration test modules included in `mvp/tests/`.
- [x] Data preparation and XES inspection scripts for the historical datasets.

### Not implemented or not yet verified

- [ ] Live Zabbix or PRTG connector to a company's monitoring environment.
- [ ] External ITSM ticket creation or production infrastructure remediation.
- [ ] Production authentication, role-based access control, and deployment security review.
- [ ] Ground-truth validation and formal performance evaluation for anomaly detection.
- [ ] A validated supervised SLA-breach prediction model.
- [ ] Successful Ollama Cloud inference in the deployed environment (the recorded `gemma4:31b` request returned HTTP 402 Payment Required; deterministic fallback worked).
- [ ] Full rerun and evidence capture for all test modules in the current repository snapshot.
- [ ] Final demonstration video.

## Known Limitations and Future Work

- The current workflow uses historical BPI 2014 data, not live company monitoring events.
- The risk screening logic is rule-based and should be reviewed with domain experts before operational use.
- Isolation Forest is unsupervised; flagged records are not confirmed incidents or proven anomalies.
- LLM explanations can use a local Ollama service or the direct Ollama Cloud API. The recorded Cloud request returned HTTP 402 Payment Required, so deterministic fallback was used; successful Cloud inference depends on account plan, billing, and usage allowance.
- API decision requests rerun the workflow to locate the recommendation.
- The current reviewer field is an operator label, not secure identity authentication or role-based authorization.
- The local escalation queue does not execute changes in external systems.
- Production integration requires platform-specific connector development, credentials management, access control, security testing, and approval by the company.

## Team

NEXORA AI is developed as an academic team project by:

- Sadeen Abdelrahman
- Joud Alsawwer
- Sara Alnairat
- Ruba Albaba
- Mariam El-Shahawy

---

<p align="center">
  <strong>NEXORA AI</strong><br/>
  <em>Analyze Incidents. Detect Risk. Decide with Evidence.</em>
</p>

<p align="center">
  Academic AI Agent Project · IT Operations Risk Intelligence
</p>
