# NEXORA AI — MVP

This folder contains the functional MVP implementation. The first milestone is
the data-loading and validation layer.

## Current milestone

- Load BPI Challenge 2014 incident and incident-activity tables.
- Prefer the normalized outputs created by `scripts/prepare_data.py`.
- Fall back to the original BPI 2014 semicolon-delimited CSVs if normalized
  outputs are not present.
- Validate the shared `Incident ID` key before any future relationship analysis.
- Load each BPI Challenge 2013 event log independently.
- Do not concatenate BPI 2013 with BPI 2014 or merge unrelated BPI 2014 tables.

## Run

From the repository root:

```bash
python scripts/prepare_data.py
python -m mvp.main
```

The data preparation step creates the normalized files under
`data/processed/`. These generated files are ignored by Git and can be
recreated locally.

## Next implementation steps

1. Add data analysis and risk detection agents.
2. Add decision support and human approval.
3. Add workflow orchestration, audit logging, and recovery handling.
4. Test one complete incident-risk workflow.
