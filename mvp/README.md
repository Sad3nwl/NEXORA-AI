# NEXORA AI — MVP

This folder contains the Phase 4 Minimum Viable Product implementation.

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

1. The dedicated Orchestrator loads and validates all four BPI 2014 tables.
2. Data Analysis summarizes incident, activity, interaction, and change records.
3. Rule-based Risk Detection screens incidents using transparent evidence.
4. ML Anomaly Detection applies an unsupervised Isolation Forest baseline to
   unusual combinations of incident attributes.
5. Decision Support generates evidence-based recommendations.
6. Human Approval records an operator's approval or rejection.
7. Audit Logging stores the human decision in an append-only JSON Lines file.
8. Action Execution checks explicit approval and adds an allowed escalation
   task to the local `mvp/actions/escalation_queue.jsonl` queue.
9. A second audit event records the action result. Repeated requests for the
   same incident/action are deduplicated.

The Orchestrator reports the exact stage that fails and which earlier stages
completed. Human approval remains outside the Orchestrator so the workflow can
be tested without console input.

### ML model scope and interpretation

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

**Safety boundary:** Only explicitly approved, allowlisted recommendations can
enter the local queue. Rejected or pending decisions cannot execute. This is a
local MVP action only; it does not create or modify a ticket in an external ITSM
system. Queue failures are reported and recorded as failed execution events.

## Run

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

- Validate anomaly rankings with domain experts and, if available, labeled
  incident outcomes; do not interpret anomaly scores as probabilities.
- Connect the local escalation queue to a real ITSM API only if authorized;
  retain approval controls and audit logging.
- Expand stage-level recovery tests and audit coverage.
- Add a dashboard and prepare the required demo video and brief progress report.

BPI Challenge 2013 is not part of this core BPI 2014 MVP workflow.
