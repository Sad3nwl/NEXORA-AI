# NEXORA AI
### Multi-Agent Intelligence for IT Operations Risk

<p align="center">
  <strong>Detect Early · Investigate Clearly · Predict Responsibly · Recommend with Evidence</strong>
</p>

NEXORA AI is an academic AI-agent project focused on helping IT operations teams understand operational incidents and identify potential service risks. It brings together operational event data, analytical methods, machine learning, and coordinated AI agents to turn fragmented records into structured findings and human-reviewable recommendations.

> **Project principle:** NEXORA AI is an operational risk and decision-support system—not a general-purpose chatbot. Its outputs should be traceable to data and evidence, and consequential actions remain subject to human review.

---

## Contents
- [At a Glance](#at-a-glance)
- [The Problem](#the-problem)
- [Project Goals](#project-goals)
- [How NEXORA AI Works](#how-nexora-ai-works)
- [Multi-Agent Design](#multi-agent-design)
- [Data Sources](#data-sources)
- [Analytics and Machine Learning](#analytics-and-machine-learning)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Inspecting the BPI 2013 Logs](#inspecting-the-bpi-2013-logs)
- [Current Implementation Status](#current-implementation-status)
- [Responsible AI and Limitations](#responsible-ai-and-limitations)
- [Roadmap](#roadmap)
- [Team](#team)

---

## At a Glance

| Item | Description |
|---|---|
| Project | NEXORA AI |
| Domain | IT incident and service operations |
| Core concept | Multi-Agent AI for operational risk analysis |
| Data | Existing IT operations CSV files and BPI Challenge 2013 XES event logs |
| Main capabilities targeted | Data analysis, risk-signal detection, prediction, investigation, recommendations |
| Interaction model | Human-supervised decision support |
| Project stage | Data preparation and MVP development |

## The Problem

IT service environments generate large volumes of incidents, activities, interactions, and change records. These records can be difficult to analyze together, especially when teams need to identify recurring issues, understand how incidents progress, or prioritize operational attention.

NEXORA AI is being developed to address four related challenges:

1. **Fragmented operational information** — useful evidence is spread across different records and event logs.
2. **Late identification of recurring issues** — patterns may become visible only after repeated incidents or service impact.
3. **Difficult prioritization** — teams need a consistent way to examine impact, activity, and other risk indicators.
4. **Limited decision context** — operational recommendations are more useful when accompanied by the evidence behind them.

## Project Goals

- Analyze historical IT incident and process data.
- Identify recurring activities and unusual operational patterns.
- Surface potential risk indicators and support incident prioritization.
- Investigate findings using relevant records and measurable evidence.
- Explore machine-learning models for risk scoring or classification where a valid target can be defined.
- Generate clear recommendations that explain their supporting evidence.
- Coordinate specialized agents through an orchestrated workflow.
- Keep authorized people responsible for reviewing consequential decisions.

## How NEXORA AI Works

The intended workflow moves from source data to a reviewable operational finding:

```mermaid
flowchart TD
    A[Operational Data Sources] --> B[Data Ingestion and Validation]
    B --> C[Operational Analytics]
    C --> D[Orchestrator Agent]
    D --> E[Risk Detection Agent]
    D --> F[Data Analysis Agent]
    D --> G[Prediction Agent]
    E --> H[Decision Support Agent]
    F --> H
    G --> H
    H --> I[Evidence-Based Findings and Recommendations]
    I --> J[Human Review]
```

1. **Ingest:** Read operational records and event logs.
2. **Validate:** Check schema, missing values, timestamps, identifiers, and data quality.
3. **Analyze:** Explore incident patterns, activity frequency, impact, and process behavior.
4. **Coordinate:** The Orchestrator assigns relevant tasks to specialist agents.
5. **Assess:** Analytical and ML components return findings or predictions when supported by data.
6. **Recommend:** The Decision Support component prepares recommendations with supporting evidence.
7. **Review:** A human user evaluates the findings before any consequential action.

## Multi-Agent Design

The following roles describe the **target architecture**. Their presence in this design does not imply that every agent has already been implemented.

| Agent | Responsibility | Expected output |
|---|---|---|
| **Orchestrator Agent** | Coordinates the investigation, selects specialist tasks, and combines their results. | Structured investigation result |
| **Risk Detection Agent** | Looks for unusual activity, repeated incidents, and potential operational warning signals. | Risk indicators and alerts |
| **Data Analysis Agent** | Examines historical records, distributions, and relationships relevant to an issue. | Evidence and analytical summary |
| **Prediction Agent** | Runs validated ML models for supported prediction tasks. | Model prediction, score, and relevant features |
| **Decision Support Agent** | Turns findings into prioritized, evidence-linked recommendations. | Recommendation with rationale and evidence |

### Agent design principles

- Agents should exchange structured outputs rather than relying on unverified free-form claims.
- Predictions must be distinguishable from observations and recommendations.
- The system should retain the source records or measurements supporting a finding.
- The Orchestrator should handle missing results and agent failures explicitly.
- Human approval is required before sensitive operational actions.

## Data Sources

NEXORA AI currently includes two groups of source data. They should be profiled independently before attempting any cross-source integration.

### 1. BPI Challenge 2013 — XES Event Logs

The repository contains three compressed XES event logs. In an event log, a **trace** represents a case and each **event** represents an activity recorded for that case.

| File | Traces / Cases | Events | Process |
|---|---:|---:|---|
| `BPI_Challenge_2013_incidents.xes.gz` | 7,554 | 65,533 | Incident management |
| `BPI_Challenge_2013_open_problems.xes.gz` | 819 | 2,351 | Open problem management |
| `BPI_Challenge_2013_closed_problems.xes.gz` | 1,487 | 6,660 | Closed problem management |
| **Total** | **9,860** | **74,544** | — |

The logs include event attributes such as:

- `concept:name` — recorded activity name.
- `time:timestamp` — event timestamp.
- `lifecycle:transition` — lifecycle or process transition.
- `impact` — recorded impact category.
- `product` — product identifier.
- `org:resource`, `org:group`, `org:role` — resource and organizational attributes.
- Country and organization-related attributes.

Attribute availability can vary between events and logs. For example, role information is not populated for every event.

The original compressed files are stored under `data/bpi2013/`.

### 2. Existing CSV Sources

| File | Data area |
|---|---|
| `data/Detail_Incident.csv` | Incident records |
| `data/Detail_Incident_Activity (1).csv` | Incident activity records |
| `data/Detail_Interaction.csv` | Service interaction records |
| `data/Detail_Change.csv` | Change-management records |

### Data integration rules

The XES logs and CSV files are separate source datasets. Do not concatenate or join them simply because they relate to IT operations. Before integration, validate:

- Case and record identifiers, including uniqueness and matching rules.
- Field definitions and whether similarly named fields mean the same thing.
- Timestamp formats, offsets, and event ordering.
- Missing values, duplicates, and inconsistent categories.
- Whether a reliable target label exists for the intended ML task.

SLA-breach prediction or delay estimation will only be considered if the source data supports a defensible target and evaluation method.

## Analytics and Machine Learning

The project will use data analysis and ML only where the available data supports the task.

| Area | Intended analysis |
|---|---|
| Exploratory Data Analysis | Incident frequency, impact distribution, activity patterns, and resource/group distributions |
| Process analysis | Case progression, event sequences, lifecycle transitions, and case duration where derivable |
| Risk-signal detection | Rule-based indicators and, if appropriate, anomaly-detection methods |
| Risk classification | Classification only after defining and validating a meaningful target |
| Prediction | A supervised model only when labels, features, and evaluation design are suitable |
| Explainability | Present the measurable factors and records that support a model output |

Possible evaluation metrics will depend on the task:

- **Classification:** precision, recall, F1-score, and ROC-AUC where appropriate.
- **Regression:** MAE and RMSE.
- **Anomaly detection:** validation against reviewed examples or suitable labels, where available.
- **Agent workflow:** task completion, evidence traceability, failure handling, and consistency.

No model accuracy or predictive performance is claimed until experiments have been run and documented.

## Technology Stack

The planned stack is shown below. Actual dependencies and implemented components should be checked against the code as development progresses.

| Layer | Technology | Purpose |
|---|---|---|
| Programming | Python | Data processing, analytics, ML, and agent logic |
| Data analysis | Pandas, NumPy | Data preparation and analysis |
| Machine Learning | Scikit-learn | Baseline ML models and evaluation |
| Agent orchestration | LangGraph | Stateful coordination of specialist agents |
| API | FastAPI, Uvicorn | Backend API |
| LLM integration | Configured LLM provider | Natural-language reasoning and explanations |
| Frontend | React, TypeScript | Planned dashboard interface |
| Database | PostgreSQL | Planned structured persistence |
| Testing | Pytest | Automated tests |
| Deployment | Docker | Planned packaging and deployment |

A vector database is not a required part of the initial data-inspection workflow. It should only be added if a concrete retrieval use case requires it.

## Repository Structure

```text
NEXORA-AI/
├── .DOCS/
│   ├── NEXORA AI - Project Proposal (1).pdf
│   └── NEXORA_AI.pptx
├── .github/
│   └── copilot-instructions.md
├── data/
│   ├── bpi2013/
│   │   ├── BPI_Challenge_2013_incidents.xes.gz
│   │   ├── BPI_Challenge_2013_open_problems.xes.gz
│   │   ├── BPI_Challenge_2013_closed_problems.xes.gz
│   │   └── README.md
│   ├── Detail_Change.csv
│   ├── Detail_Incident.csv
│   ├── Detail_Incident_Activity (1).csv
│   └── Detail_Interaction.csv
├── scripts/
│   └── inspect_xes.py
├── requirements.txt
├── .gitignore
└── README.md
```

As implementation grows, modules for agents, workflows, models, APIs, tests, and frontend assets can be added. They are not shown as existing folders until they are committed to the repository.

## Getting Started

### Prerequisites

- Python 3.10 or newer.
- Git.
- A local clone of this repository.

### Clone the repository

```bash
git clone https://github.com/Sad3nwl/NEXORA-AI.git
cd NEXORA-AI
```

### Create a virtual environment

**Windows (PowerShell):**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Inspect the BPI 2013 event logs

The XES inspection script uses the Python standard library, so no third-party package installation is needed for this step.

```bash
python scripts/inspect_xes.py
```

To export each event log as a flat CSV and write a JSON summary:

```bash
python scripts/inspect_xes.py --export-csv
```

The script reads `*.xes.gz` files from `data/bpi2013/`. By default, it writes the summary and optional CSV exports to `data/processed/bpi2013/`.

For more details, see [the BPI 2013 data notes](data/bpi2013/README.md).

> **Note:** The XES inspection command is the current reproducible entry point. The full multi-agent application, API, dashboard, and database setup instructions will be added when those components are implemented.

## Current Implementation Status

This section distinguishes what is present in the repository from the intended system design.

| Component | Status |
|---|---|
| Project proposal and presentation | Available in `.DOCS/` |
| Existing operational CSV sources | Available in `data/` |
| BPI 2013 incident and problem event logs | Available in `data/bpi2013/` |
| XES structural inspection and optional CSV export | Implemented in `scripts/inspect_xes.py` |
| Multi-agent orchestration | Planned |
| Specialist agent implementations | Planned |
| Trained and evaluated risk model | Not yet documented as implemented |
| Backend API and dashboard | Planned |
| Database and deployment | Planned |

The project is under active development. This README will be updated as implementation and evaluation results become available.

## Responsible AI and Limitations

NEXORA AI is intended to support operational teams, not to replace their judgment.

- **Evidence first:** Findings should reference the records, features, or calculations that support them.
- **No unsupported predictions:** Do not present a risk score, SLA estimate, or model result unless the target and evaluation are valid.
- **Human oversight:** Recommendations must not trigger sensitive operational actions without authorized review.
- **Data protection:** Credentials and secrets must not be committed. Access to sensitive operational data should be controlled.
- **Data quality:** Missing, inconsistent, or ambiguous fields must be reported rather than silently treated as facts.
- **Source separation:** Keep source datasets distinguishable unless validated relationships justify integration.

## Roadmap

- [x] Add BPI Challenge 2013 incident and problem event logs.
- [x] Document the event-log structure and data handling rules.
- [x] Add a script to inspect XES logs and optionally export event-level CSV files.
- [ ] Profile and validate all CSV and XES sources.
- [ ] Define measurable operational risk indicators and valid prediction targets.
- [ ] Implement the data-processing and analytics pipeline.
- [ ] Implement specialist agents and the Orchestrator workflow.
- [ ] Integrate and evaluate an ML baseline where justified by the data.
- [ ] Add evidence-based decision support and human review.
- [ ] Build and test the MVP interface and API.
- [ ] Document reproducible evaluation results.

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
  <em>Detect Early. Understand Deeper. Decide Smarter.</em>
</p>

<p align="center">
  Academic AI Agent Project · IT Operations Risk Intelligence
</p>
