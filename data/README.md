# Data Preparation

NEXORA AI uses two historical sources: BPI Challenge 2013 (three compressed
XES event logs) and BPI Challenge 2014 (four semicolon-delimited CSV tables).

## Run

From the repository root:

```bash
python scripts/prepare_data.py
```

Optional custom paths:

```bash
python scripts/prepare_data.py --data-dir data --output-dir data/processed
```

The script:

1. Flattens each BPI 2013 XES log into event rows.
2. Reads each BPI 2014 CSV using its semicolon delimiter.
3. Adds common metadata fields while preserving original source columns.
4. Writes each source table to its own normalized CSV.
5. Creates `data/processed/data_preparation_report.json` with row counts,
   source columns, duplicate counts, and empty-value counts.

## Important data rules

- BPI 2013 and BPI 2014 are never concatenated or joined.
- The four BPI 2014 tables are also processed independently.
- Original columns and values are retained in the normalized outputs.
- Common fields are convenience fields, not claims that the sources have
  identical meanings.
- Empty values remain empty strings; no missing values are imputed here.
- Generated files are ignored by Git and should be recreated locally.

This is the first MVP preparation step, not a final modeling dataset. Feature
engineering, validated relationships, and prediction targets are handled in
later stages.
