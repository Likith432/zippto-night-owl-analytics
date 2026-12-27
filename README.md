# Zippto Night Owl: are late-night orders making or losing money?

Cleans about 340,000 raw order rows and shows the evidence for each cleaning decision (requirement M1).

## Run

    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # Mac or Linux
    pip install -r requirements.txt
    python run_audit.py             # data quality report
    python run_pipeline.py          # analysis-ready tables
    python run_sql.py               # the 12 answers
    python run_economics.py         # unit economics
    python run_experiment.py        # free delivery experiment
    jupyter notebook notebooks

## Layout

| Path | Contents |
|---|---|
| data/raw | Supplied files, never edited |
| src/config.py | Paths and business rules |
| src/cleaning.py | Time zones, city spellings, duplicates, test and refund rows |
| src/features.py | Analysis columns and the store-night table |
| src/checks.py | Pass/fail and integrity checks |
| src/audit.py | Before/after counts and impact of each fix |
| sql | Schema, one query per question, unit economics, sensitivity |
| src/economics.py | Break-even, day-night gap, scenarios, uncertainty, charts |
| src/experiment.py, src/experiment_report.py | Randomisation checks, effects, novelty |
| reports/experiment.md | **Should free delivery stay?** |
| reports/unit_economics.md | **Are night orders margin-positive?** |
| src/answers.py, src/verify.py | Answer table, and a pandas cross-check of the SQL |
| reports/answers.md | **The 12 answers with queries** |
| docs/data_dictionary.md | Tables and added columns |
| notebooks | Exploration with charts |
| outputs, data/processed | Created by the run scripts |

## Cleaning decisions

| Decision | Why |
|---|---|
| Timestamps ending in Z get +5:30, others are left alone | Only legacy_pos writes Z. After conversion both systems have the same hour-of-day pattern. |
| One row per order_id, app copy kept | Copies agree on every business field, and the run stops if they ever do not. |
| Test orders excluded | Flagged is_test, and IDs start with T. |
| Refunds take the sale's time | Otherwise a refund could move between night and day. |
| Cancelled orders excluded | Not delivered. |
| Contribution margin does not deduct refunds | The cost sheet formula does not list them. The stricter reading is in reports/answers.md. |
