# Zippto Night Owl: are late-night orders making or losing money?

Cleans about 340,000 raw order rows and shows the evidence for each cleaning decision (requirement M1).

## Result

Night delivery loses ₹21.52 per order (day earns ₹97.17). Free delivery lifted night orders 14.85% but
needed 66% to break even, so it should not be rolled out. Details are on the dashboard's first page.

## Run the dashboard

    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # Mac or Linux
    pip install -r requirements-dev.txt
    streamlit run app.py

The dashboard data is committed in data/dashboard, so nothing needs building first.

## Rebuild and check everything

    python run_audit.py             # data quality report
    python run_pipeline.py          # analysis-ready tables
    python run_sql.py               # the 12 answers
    python run_economics.py         # unit economics
    python run_experiment.py        # free delivery experiment
    python run_dashboard_data.py    # dashboard data, checked against the SQL answers
    jupyter notebook notebooks

## Dashboard pages

| Page | Question it answers |
|---|---|
| Decision | Is night making money, and what should we do? |
| Key figures | How is performance for the chosen filters? |
| Unit economics | Where does the money go, and what would fix it? |
| Cities and stores | Which stores cover their cost? Drill down to orders |
| Customers and delivery | Is night a habit? Is delivery reliable? |
| Free delivery test | Did it pay, did the effect last, could it be wrong? |
| Data and definitions | Can the numbers be trusted? |

Filters (week, city, hour band, experiment group) apply across pages. Where a figure must not be
filtered (the decision, the randomised test), the page says so.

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
| app.py, views/ | Streamlit dashboard: shared filters and seven pages |
| src/dashboard_data.py | Builds the dashboard tables in pandas, independently of the SQL |
| data/dashboard | Committed tables the dashboard reads |
| src/metrics.py, src/ui.py | Metric definitions and shared page pieces |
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
