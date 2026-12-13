# NEXORA AI — MVP

This folder contains the Phase 4 Minimum Viable Product implementation.

## BPI Challenge 2014 data sources

The MVP uses the four BPI Challenge 2014 tables independently:

1. `Detail_Incident.csv` — incident records.
2. `Detail_Incident_Activity (1).csv` — incident activity records.
3. `Detail_Interaction.csv` — interaction records.
4. `Detail_Change.csv` — change records.

The data preparation script prefers the raw source files in `data/` and creates
normalized copies under `data/processed/bpi2014/`. The MVP loader prefers
those normalized copies and falls back to the original semicolon-delimited
source CSVs.

The current analysis summarizes all four tables. Incident and activity IDs are
validated, and Interaction and Change are summarized separately. The current
implementation deliberately does not perform unsupported cross-table joins.

## Current MVP workflow

1. Load and validate all four BPI 2014 source tables.
2. Generate descriptive summaries for incident, activity, interaction, and
   change records.
3. Screen incident records using a transparent rule-based risk baseline.
4. Generate evidence-based decision-support recommendations.
5. Request human approval or rejection and record the decision in the audit log.

**Important:** The risk baseline is rule-based, not a trained machine-learning
model. Approval is recorded for demonstration; the current MVP does not execute
an external ITSM action or modify a live ticket.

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

- Add a dedicated Orchestrator component rather than coordinating stages only
  in the command-line entry point.
- Integrate and evaluate a trained ML model; current risk screening is a
  transparent rules-based baseline.
- Implement a controlled, demonstrable action after approval (for example,
  writing an escalation task to a local action queue), with execution status
  and recovery handling. Do not connect to or change a live ITSM system without
  authorization.
- Expand stage-level error handling, recovery tests, and audit coverage.
- Add a dashboard and prepare the required demo video and brief progress report.

BPI Challenge 2013 is not part of this core BPI 2014 MVP workflow.
