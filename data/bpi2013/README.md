# BPI Challenge 2013 Event Logs

This directory stores the BPI Challenge 2013 compressed XES event logs, which are one of NEXORA AI's two historical data sources. The second source is the BPI Challenge 2014 CSV dataset stored in the parent `data/` directory.

| File | Cases / Traces | Events | Log scope |
|---|---:|---:|---|
| `BPI_Challenge_2013_incidents.xes.gz` | 7,554 | 65,533 | Incident management |
| `BPI_Challenge_2013_open_problems.xes.gz` | 819 | 2,351 | Open problem management |
| `BPI_Challenge_2013_closed_problems.xes.gz` | 1,487 | 6,660 | Closed problem management |
| **Total** | **9,860** | **74,544** | — |

Counts above were measured by parsing the uploaded XES files. A trace is counted as one case; events are counted across all traces.

## Relationship to the BPI Challenge 2014 data

NEXORA AI uses both BPI Challenge 2013 and BPI Challenge 2014 as historical data sources. The BPI Challenge 2013 logs are event-based XES files; the BPI Challenge 2014 files are semicolon-delimited CSV tables covering incidents, incident activities, interactions, and changes. Keep their original schemas and identifiers distinct. Do not concatenate or join records across the two challenges unless a valid, documented mapping is established.

## Important attributes

The logs contain event-level attributes including:

- `concept:name`: activity name.
- `time:timestamp`: event timestamp (including the source offset where present).
- `lifecycle:transition`: lifecycle or process state.
- `impact`: recorded impact category.
- `product`: product identifier.
- `org:resource`, `org:group`, `org:role`: resource and organizational information.
- Country and organization-related attributes.

Not every attribute is present on every event. In particular, role information is not complete across all logs.

## Processing

Run the structural inspection:

```bash
python scripts/inspect_xes.py
```

Create a flattened event CSV for each log and a JSON summary:

```bash
python scripts/inspect_xes.py --export-csv
```

Outputs are written to `data/processed/bpi2013/`. The parser uses only the Python standard library.

## Data handling rules

1. Keep incidents, open problems, and closed problems as separate source logs.
2. Do not concatenate cases across logs without checking identifier uniqueness and process meaning.
3. Preserve original timestamps and offsets before any timezone normalization.
4. Validate missing values, duplicate events, and event ordering before modeling.
5. Do not infer SLA breach labels unless a documented target can be derived from available fields.

The source files are stored in compressed XES format to preserve the original event-log representation.
