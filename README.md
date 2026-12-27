# Zippto Night Owl: are late-night orders making or losing money?

Cleans about 340,000 raw order rows and shows the evidence for each cleaning decision (requirement M1).

## Run

    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # Mac or Linux
    pip install -r requirements.txt
    python run_audit.py
    jupyter notebook notebooks/01_data_quality_audit.ipynb

## Layout

| Path | Contents |
|---|---|
| data/raw | Supplied files, never edited |
| src/config.py | Paths and business rules |
| src/cleaning.py | Time zones, city spellings, duplicates, test and refund rows |
| src/checks.py | Pass/fail and integrity checks |
| src/audit.py | Before/after counts and impact of each fix |
| notebooks | Exploration with charts |
| outputs, data/processed | Created by run_audit.py |

## Cleaning decisions

| Decision | Why |
|---|---|
| Timestamps ending in Z get +5:30, others are left alone | Only legacy_pos writes Z. After conversion both systems have the same hour-of-day pattern. |
| One row per order_id, app copy kept | Copies agree on every business field, and the run stops if they ever do not. |
| Test orders excluded | Flagged is_test, and IDs start with T. |
| Refunds take the sale's time | Otherwise a refund could move between night and day. |
| Cancelled orders excluded | Not delivered. |
