# NEXORA AI — MVP

This folder contains the Phase 4 Minimum Viable Product implementation.

## PostgreSQL persistence

NEXORA supports PostgreSQL persistence for audit events and human decisions
(the decision is stored as an audit event). Configure the `DATABASE_URL`
environment variable to activate it. The application creates the
`audit_events` table automatically on first database use.

For local development without a database, the existing append-only JSONL
audit log remains available as a fallback. The action escalation queue remains
a local JSONL queue; PostgreSQL does not mean that an external ITSM ticket is
created or executed.

### Configure locally

1. Create a PostgreSQL database.
2. Set `DATABASE_URL` in your local environment or untracked `.env` file.
3. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Example URL format:

```text
postgresql://USER:PASSWORD@HOST:5432/DATABASE
```

The application normalizes Render's `postgres://` URL format and uses the
Psycopg 3 driver. Never commit database credentials or a populated `.env`
file. On Render, use the database's internal connection URL when the API
service and database are in the same region/workspace, and store it as the
`DATABASE_URL` environment variable.

The `GET /audit` endpoint reads from PostgreSQL when configured and otherwise
reads the local JSONL fallback. PostgreSQL connection errors are surfaced
rather than silently writing to a different store.

## BPI Challenge 2014 data sources

The MVP uses the four BPI Challenge 2014 tables independently:

1. `Detail_Incident.csv` — incident records.
2. `Detail_Incident_Activity (1).csv` — incident activity records.
3. `Detail_Interaction.csv` — interaction records.
4. `Detail_Change.csv` — change records.

The data preparation script creates normalized copies under
`data/processed/bpi2014/`. The MVP loader prefers those normalized copies and
falls back to the original semicolon-delimited source CSVs.

The current analysis summarizes all four tables. Incident and activity IDs are
validated, and Interaction and Change are summarized separately. The current
implementation deliberately does not perform unsupported cross-table joins.

## Current MVP workflow

1. The LangGraph Orchestrator runs the existing Python workflow as a graph node and preserves stage-level failure context. The Python pipeline loads and validates all four BPI 2014 tables.
2. Data Analysis summarizes incident, activity, interaction, and change records.
3. Rule-based Risk Detection screens incidents using transparent evidence.
4. ML Anomaly Detection applies an unsupervised Isolation Forest baseline to unusual combinations of incident attributes.
5. Decision Support generates evidence-based recommendations.
6. Human Approval records an operator's approval or rejection.
7. Audit Logging persists decisions and action outcomes in PostgreSQL when configured, with JSONL fallback for local development.
8. Action Execution checks explicit approval and adds an allowed escalation task to the local `mvp/actions/escalation_queue.jsonl` queue.
9. A second audit event records the action result. Repeated requests for the same incident/action are deduplicated.
10. An evidence-grounded LLM explanation node can explain existing rule-based recommendations using supplied evidence. It cannot change risk levels, choose a different executable action, approve a decision, or execute an action.
11. The Streamlit dashboard presents graph workflow results and provides an explicit human approval/rejection interface.
12. A FastAPI backend exposes health, workflow, audit, queue, and human decision endpoints.

The Orchestrator reports the exact stage that fails and which earlier stages completed. Human approval remains outside the Orchestrator so the workflow can be tested without console input.

## Dashboard

Run the dashboard from the repository root:

```bash
python -m pip install -r requirements.txt
python -m streamlit run mvp/dashboard.py
```

The dashboard includes Executive Overview, Risk Detection, ML Anomalies,
Recommendations & Approval, and Audit & Action Queue. The workflow is cached
between dashboard interactions so model fitting is not repeated on every UI
rerun. Use **Refresh analysis** to clear the cache and run the workflow again.

Only recommendations in the action allowlist can be approved for local queue
execution. Other recommendations can be rejected but cannot trigger an action.
All approvals, rejections, and action outcomes are recorded in the audit log.

## ML model scope and interpretation

Isolation Forest is an **unsupervised anomaly-detection model**. It uses the
available incident attributes `Priority`, `Impact`, `Urgency`,
`# Reassignments`, and a binary indicator derived from `Reopen Time` when
those columns are present. It does not use resolution/closure timestamps.

The default contamination setting is 5%, and a fixed random state makes the
MVP run reproducible. The model ranks unusual records and flags anomalies.
An anomaly is not automatically a high-risk incident, a failure, or an SLA
breach. Anomaly scores are not probabilities. Since this dataset does not
provide a validated target label for SLA-breach prediction in this workflow,
the MVP does not report supervised accuracy or claim SLA prediction.

The rule-based risk assessment remains separate and explainable. The anomaly
output is an additional signal, not a replacement for the rule-based risk level.

## API and integration status

The MVP uses LangGraph to orchestrate the existing Python analysis pipeline and FastAPI to expose workflow and human-decision endpoints. The optional OpenAI Responses API integration produces evidence-grounded explanations. Set `OPENAI_API_KEY` in a local `.env` file to enable it; without a key or if the API fails, the system falls back to the deterministic rule-based rationale. Isolation Forest from scikit-learn is the ML model used in the MVP.

**Safety boundary:** Only explicitly approved, allowlisted recommendations can
enter the local queue. Rejected or pending decisions cannot execute. This is a
local MVP action only; it does not create or modify a ticket in an external ITSM
system. Queue failures are reported and recorded as failed execution events.

## Run the API backend

From the repository root:

```bash
python -m pip install -r requirements.txt
uvicorn mvp.api:app --reload
```

Open `http://127.0.0.1:8000/docs` for interactive API documentation. The API
provides `GET /health`, `GET /workflow`, `GET /audit`, `GET /queue`, and
`POST /decisions/{incident_id}`. The decision endpoint requires an explicit
`approve` or `reject` value and reviewer name. Approval can only enqueue
allowlisted actions in the local queue; it never modifies an external ITSM
system.

To enable LLM explanations, copy `.env.example` to `.env` and add your own
OpenAI API key locally. Never commit `.env`. The default model can be
overridden with `OPENAI_MODEL`. API failures are handled with a deterministic
explanation fallback.

## Run tests and CLI

From the repository root, with the project's Python virtual environment active:

```bash
python scripts/prepare_data.py
python -m unittest discover -s mvp/tests -v
python -m mvp.main
```

The preparation report is written to
`data/processed/data_preparation_report.json`. Generated processed data is
intended to be recreated locally and may be excluded from Git.

## Current limitations and remaining Phase 4 work

- Configure a real PostgreSQL instance and set `DATABASE_URL` in the runtime environment before deployment.
- Validate anomaly rankings with domain experts and, if available, labeled incident outcomes; do not interpret anomaly scores as probabilities.
- Connect the local escalation queue to a real ITSM API only if authorized; retain approval controls and audit logging.
- Add authentication and authorization before exposing the API beyond localhost or a trusted environment.
- Expand model evaluation with expert-reviewed outcomes and broaden integration tests.
- Prepare the required demo video and brief progress report.

BPI Challenge 2013 is not part of this core BPI 2014 MVP workflow.
