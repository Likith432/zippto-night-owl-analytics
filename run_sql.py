"""Answer the 12 business questions in SQL and verify them:  python run_sql.py"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)                                    # schema.sql uses paths relative to the project
sys.path.insert(0, str(ROOT / "src"))

import duckdb
import answers
import config as cfg
from verify import compare


def connect():
    if not (cfg.PROCESSED / "delivered_orders.csv").exists():
        sys.exit("Run  python run_pipeline.py  first.")
    con = duckdb.connect()                        # in memory, rebuilt on every run
    con.execute((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
    return con


def main():
    con = connect()
    out = cfg.OUTPUTS / "sql_answers"
    out.mkdir(parents=True, exist_ok=True)

    results, queries = {}, []
    for path in sorted((ROOT / "sql/questions").glob("q*.sql")):
        query = path.read_text(encoding="utf-8")
        queries.append(query)
        results[path.stem[:3]] = con.execute(query).df()
        results[path.stem[:3]].to_csv(out / f"{path.stem}.csv", index=False)

    check = compare(results)
    check.to_csv(out / "verification.csv", index=False)
    if not check["match"].all():
        sys.exit("SQL and pandas disagree:\n" + check[~check["match"]].to_string(index=False))

    sensitivity = con.execute((ROOT / "sql/sensitivity.sql").read_text(encoding="utf-8")).df()
    stability = answers.city_stability(con)
    sensitivity.to_csv(out / "sensitivity.csv", index=False)
    stability.to_csv(out / "q07_city_stability.csv", index=False)
    answers.write(results, queries, sensitivity, stability)

    print(f"{int(check['match'].sum())} of {len(check)} answer checks match the independent pandas version")
    print("Answer table: reports/answers.md")


if __name__ == "__main__":
    main()
