# NEXORA AI
### Local Multi-Agent Intelligence for IT Operations Risk

<p align="center">
  <strong>Connect Locally · Detect Early · Investigate Clearly · Recommend with Evidence</strong>
</p>

NEXORA AI is an academic multi-agent AI project designed to help IT operations teams identify recurring incidents, investigate operational risks, and make evidence-based decisions.

**The intended production integration is with the IT monitoring system already used by the company**, such as Zabbix or PRTG. NEXORA is designed to connect to that system from within the company's environment through a local connector and an authorized integration interface. The company does not need to upload its live monitoring data to this GitHub repository.

> **Core principle:** Company operational data stays inside the company's environment. Public or sample datasets in this repository are for development and testing only; they are not a substitute for the company's live monitoring source.

NEXORA AI is an operational risk and decision-support system—not a general-purpose chatbot. It is intended to coordinate specialized agents, provide traceable findings, and keep consequential decisions under human control.

---

## Contents

- [Project Overview](#project-overview)
- [The Problem](#the-problem)
- [Proposed Local Integration](#proposed-local-integration)
- [System Workflow](#system-workflow)
- [Multi-Agent Architecture](#multi-agent-architecture)
- [Development and Test Data](#development-and-test-data)
- [Analytics and Machine Learning](#analytics-and-machine-learning)
- [Security and Data Protection](#security-and-data-protection)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Current Implementation Status](#current-implementation-status)
- [MVP Development Roadmap](#mvp-development-roadmap)
- [Team](#team)

---

## Project Overview

IT departments already use monitoring platforms to observe infrastructure, services, alerts, and operational events. NEXORA AI is intended to work **alongside the company's existing monitoring platform**, not replace it.

The proposed integration pattern is:

1. The company's monitoring platform (for example, Zabbix or PRTG) continues monitoring its environment.
2. A NEXORA local connector runs inside the company's network or approved on-premises environment.
3. The connector retrieves only the monitoring information required for the approved analysis, using the platform's supported API or integration mechanism.
4. NEXORA's analytics and agents examine the information locally and produce findings, risk indicators, and recommendations.
5. Authorized IT staff review the results. NEXORA does not independently perform sensitive production changes.

**Zabbix and PRTG are examples of possible monitoring platforms, not integrations already implemented or tested by this repository.** The exact connector depends on the platform, version, configuration, API permissions, and the company's security requirements.

## The Problem

IT operations teams may face challenges such as:

- Monitoring alerts and incident context spread across multiple views.
- Repeated incidents that are difficult to recognize early.
- Difficulty prioritizing alerts based on impact and historical patterns.
- Time-consuming investigation of related events.
- Recommendations that do not clearly show the evidence behind them.

NEXORA AI aims to turn relevant monitoring events and historical operational context into structured, explainable decision support.

## Proposed Local Integration

### Target architecture

```mermaid
flowchart TD
    A[Company IT Environment] --> B[Existing Monitoring Platform]
    B -->|Authorized local API / integration| C[NEXORA Local Connector]
    C --> D[Local Validation and Data Processing]
    D --> E[Analytics and ML Components]
    E --> F[Multi-Agent Orchestrator]
    F --> G[Risk Detection Agent]
    F --> H[Data Analysis Agent]
    F --> I[Prediction Agent]
    G --> J[Decision Support Agent]
    H --> J
    I --> J
    J --> K[Local NEXORA Dashboard]
    K --> L[Authorized IT Staff Review]
```

### Integration requirements

The connector is intended to:

- Operate within the company's network or approved on-premises environment.
- Use the monitoring platform's supported API or integration interface.
- Use dedicated, least-privilege credentials; read-only access is preferred for the initial MVP.
- Retrieve only the fields and event types needed for the selected workflow.
- Validate incoming data and handle API failures, timeouts, and unavailable monitoring services.
- Keep company monitoring data, credentials, and operational records out of GitHub.

The connector is a planned component. The repository does not currently claim a working Zabbix or PRTG connection. A real integration must be configured and tested against the company's actual monitoring platform in its approved environment.

## System Workflow

The intended end-to-end MVP workflow is:

1. **Monitor:** The existing company platform collects infrastructure and service monitoring information.
2. **Connect:** The local connector retrieves authorized alerts or events.
3. **Validate:** NEXORA checks required fields, timestamps, identifiers, and data quality.
4. **Analyze:** Analytics components identify patterns, repetitions, and relevant operational context.
5. **Coordinate:** The Orchestrator delegates investigation tasks to specialist agents.
6. **Assess:** Agents return structured findings and model outputs where supported by validated data.
7. **Recommend:** Decision Support produces a prioritized recommendation with supporting evidence.
8. **Review:** An authorized IT employee reviews the result before any operational action.

## Multi-Agent Architecture

These are the planned agent responsibilities; they should not be interpreted as proof that each agent has already been implemented.

| Agent | Responsibility | Expected output |
|---|---|---|
| **Orchestrator Agent** | Coordinates the workflow and specialist agents. | Structured investigation result |
| **Risk Detection Agent** | Identifies unusual monitoring patterns, repeated alerts, and possible risk signals. | Risk indicators and alert context |
| **Data Analysis Agent** | Examines event history and relevant operational relationships. | Evidence and analytical summary |
| **Prediction Agent** | Runs validated ML models for supported prediction tasks. | Prediction, score, and relevant features |
| **Decision Support Agent** | Combines evidence and prepares recommendations for human review. | Prioritized recommendation and rationale |

### Agent design principles

- Use structured inputs and outputs between agents.
- Distinguish observed monitoring facts from model predictions and generated explanations.
- Link findings to the source events or measurements that support them.
- Handle missing data, timeouts, and agent failures explicitly.
- Require human review before sensitive operational actions.

## Development and Test Data

NEXORA AI uses **both BPI Challenge 2013 and BPI Challenge 2014** as historical development and evaluation data sources. They are complementary datasets with different formats and schemas, so they must be inspected and analyzed separately before any cross-dataset comparison or integration. Neither dataset is a live company monitoring feed. The intended production source remains the company's existing monitoring platform through the local connector described above.

### BPI Challenge 2013 — XES event logs

The repository includes three compressed event logs from the BPI Challenge 2013:

| File | Traces / Cases | Events | Process |
|---|---:|---:|---|
| `BPI_Challenge_2013_incidents.xes.gz` | 7,554 | 65,533 | Incident management |
| `BPI_Challenge_2013_open_problems.xes.gz` | 819 | 2,351 | Open problem management |
| `BPI_Challenge_2013_closed_problems.xes.gz` | 1,487 | 6,660 | Closed problem management |
| **Total** | **9,860** | **74,544** | — |

An XES trace represents a case; events represent activities recorded within that case. Available attributes include:

- `concept:name` — activity name.
- `time:timestamp` — event timestamp.
- `lifecycle:transition` — lifecycle transition.
- `impact` — impact category, where available.
- `product` — product identifier, where available.
- `org:resource`, `org:group`, and `org:role` — resource and organizational attributes, where available.

Attribute availability varies across events and logs. These historical event logs can support development experiments such as process analysis, event-frequency analysis, and investigation of incident patterns. They are not a real-time monitoring connection.

### BPI Challenge 2014 — CSV datasets

The repository also contains the following BPI Challenge 2014 service-management CSV files. They form the second historical data source alongside the BPI Challenge 2013 XES event logs:

| File | Data area |
|---|---|
| `data/Detail_Incident.csv` | Incident records |
| `data/Detail_Incident_Activity (1).csv` | Incident activity records |
| `data/Detail_Interaction.csv` | Service interaction records |
| `data/Detail_Change.csv` | Change-management records |

These files complement the BPI Challenge 2013 logs. Their schemas, provenance, and suitability must be checked before joining records within the dataset or comparing results across the two BPI challenges. Do not merge the 2013 and 2014 records as if they share identifiers or identical process definitions. Do not add real company monitoring exports, credentials, personal information, or confidential operational records to this public repository.

### Data validation rules

Before joining datasets or training models, validate:

- Identifiers, uniqueness, and relationship keys.
- Field definitions and category meanings.
- Timestamp formats, time zones, and event ordering.
- Missing values, duplicates, and inconsistent records.
- Whether the intended prediction target is genuinely supported by the data.

SLA breach prediction or delay estimation must not be claimed unless a defensible target and evaluation method can be established.

## Analytics and Machine Learning

The project aims to combine operational analytics with machine learning where the data supports a meaningful task.

| Area | Intended approach |
|---|---|
| Exploratory analysis | Incident frequency, impact distribution, event patterns, and resource/group distributions |
| Process analysis | Case progression, event sequences, lifecycle transitions, and duration where derivable |
| Risk-signal detection | Transparent rules and suitable anomaly-detection methods |
| Risk classification | Only after defining and validating a meaningful target |
| Prediction | Supervised learning only when suitable labels and evaluation data exist |
| Explainability | Show measurable factors and source events supporting an output |

Potential evaluation metrics depend on the task: precision, recall, F1-score, ROC-AUC for suitable classification tasks; MAE and RMSE for regression; and reviewed examples or suitable labels for anomaly detection.

No model performance or accuracy is claimed until the experiments have been run and documented.

## Security and Data Protection

Keeping company data inside the company environment is a core design requirement, not an optional feature.

- **Local processing:** The intended production connector and analysis pipeline run within the company's approved environment.
- **No company-data upload:** Live monitoring data must not be uploaded to this GitHub repository.
- **No external data transfer by default:** Company records must not be sent to an external LLM, cloud service, or third-party endpoint. Any future exception would require explicit company authorization and a separate security review; it is not part of the default design.
- **Least privilege:** Use dedicated credentials with the minimum permissions required; prefer read-only access for the MVP.
- **Secret management:** Store credentials in approved local secret storage or environment configuration, never in source code or Git.
- **Access control and auditability:** Restrict dashboard and connector access and record relevant system activity.
- **Human approval:** Do not execute high-impact operational changes automatically.

These are design requirements. They must be implemented and verified as part of the MVP; this README does not claim that all controls are already active.

## Technology Stack

The following is the proposed stack. Each component's implementation status is tracked separately below.

| Layer | Technology | Purpose |
|---|---|---|
| Programming | Python | Data processing, analytics, ML, and connector logic |
| Data analysis | Pandas, NumPy | Data preparation and analysis |
| Machine Learning | Scikit-learn | Baseline models and evaluation |
| Agent orchestration | LangGraph | Stateful coordination of specialist agents |
| Backend API | FastAPI, Uvicorn | Local application API |
| Monitoring integration | Zabbix or PRTG API / supported integration | Planned connection to the company's existing platform |
| Frontend | React, TypeScript | Planned dashboard |
| Database | PostgreSQL | Planned local persistence, if required |
| Testing | Pytest | Automated tests |
| Packaging | Docker | Possible deployment option, subject to company environment |

The exact monitoring integration and deployment approach will be selected after confirming the company's platform, version, network architecture, and security policies. A vector database is not required unless a specific retrieval use case justifies it.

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

Agent, connector, API, dashboard, model, and test modules will be added as they are implemented. They are not listed as existing directories yet.

## Getting Started

### Requirements

- Python 3.10 or newer.
- Git.

### Clone the repository

```bash
git clone https://github.com/Sad3nwl/NEXORA-AI.git
cd NEXORA-AI
```

### Create a virtual environment

**Windows PowerShell:**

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

The current XES inspection script uses the Python standard library:

```bash
python scripts/inspect_xes.py
```

To export event-level CSV files and a JSON summary:

```bash
python scripts/inspect_xes.py --export-csv
```

The script reads `*.xes.gz` files from `data/bpi2013/` and writes its outputs under `data/processed/bpi2013/` by default.

> **Current entry point:** XES inspection is the reproducible workflow currently available in the repository. The local monitoring connector and full multi-agent application are planned and require implementation and testing.

## Current Implementation Status

This table separates existing repository contents from planned capabilities.

| Component | Status |
|---|---|
| Project proposal and presentation | Available in `.DOCS/` |
| BPI Challenge 2013 sample event logs | Available in `data/bpi2013/` |
| Project CSV files | Available in `data/` |
| XES inspection and optional CSV export | Implemented in `scripts/inspect_xes.py` |
| Local monitoring connector | Planned; not yet claimed as implemented |
| Zabbix integration | Not yet implemented or verified |
| PRTG integration | Not yet implemented or verified |
| Multi-agent orchestration and specialist agents | Planned |
| Trained and evaluated risk model | Not yet documented as implemented |
| Local API and dashboard | Planned |
| Production security controls | Design requirements; implementation and verification pending |

## MVP Development Roadmap

- [x] Add BPI Challenge 2013 event logs for development and testing.
- [x] Add a script to inspect XES logs and optionally export event-level CSV files.
- [x] Document the intended local-monitoring integration principle.
- [ ] Confirm the company's monitoring platform, version, and approved integration method.
- [ ] Implement a local, read-only connector for the selected monitoring platform.
- [ ] Add input validation, authentication, timeout handling, and connector error recovery.
- [ ] Define a complete MVP workflow using monitoring events or the development sample data.
- [ ] Implement the Orchestrator and specialist agent components.
- [ ] Implement and evaluate an ML baseline where justified by the data.
- [ ] Produce evidence-linked recommendations and a human-review step.
- [ ] Test the end-to-end workflow and document limitations.
- [ ] Add a local dashboard/API if required by the MVP scope.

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
  <em>Connect Locally. Detect Early. Decide with Evidence.</em>
</p>

<p align="center">
  Academic AI Agent Project · IT Operations Risk Intelligence
</p>
