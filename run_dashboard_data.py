"""Build the files the dashboard reads:  python run_dashboard_data.py

The figures are calculated in pandas. If DuckDB is installed and run_pipeline.py has been run,
they are also compared with the SQL answers, and any difference stops the run.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

import config as cfg
import dashboard_data
from metrics import breakdown, kpis


def compare_with_sql(orders):
    from run_sql import connect
    con = connect()
    sql = lambda name: con.execute((ROOT / "sql/questions" / f"{name}.sql").read_text(encoding="utf-8")).df()
    post = orders[orders.is_post_launch]
    night, day = kpis(post[post.is_night]), kpis(post[~post.is_night])
    q04 = sql("q04_average_order_value").set_index("period").aov
    q05 = sql("q05_on_time_rate").set_index("period").on_time_pct
    q06 = sql("q06_contribution_margin").set_index("period").cm_per_order
    q09 = sql("q09_refund_rate").set_index("period").refund_rate_pct
    rows = [("Q1 delivered orders", len(orders), sql("q01_delivered_orders").iloc[0, 0]),
            ("Q3 night share %", kpis(post)["night_share"], sql("q03_night_order_share").night_share_pct[0]),
            ("Q4 night AOV", night["aov"], q04["night"]), ("Q4 day AOV", day["aov"], q04["day"]),
            ("Q5 night on-time %", night["on_time"], q05["night"]),
            ("Q5 day on-time %", day["on_time"], q05["day"]),
            ("Q6 night CM per order", night["cm_per_order"], q06["night"]),
            ("Q6 day CM per order", day["cm_per_order"], q06["day"]),
            ("Q8 night repeat %", night["repeat_rate"], sql("q08_night_repeat_rate").night_repeat_rate_pct[0]),
            ("Q9 night refund %", night["refund_rate"], q09["night"]),
            ("Q9 day refund %", day["refund_rate"], q09["day"])]
    q02 = sql("q02_net_gmv_by_city").set_index("city").net_gmv
    q07 = sql("q07_worst_city_at_night").set_index("city").cm_per_night_order
    everything = breakdown(post, "city").set_index("city")
    at_night = breakdown(post[post.is_night], "city").set_index("city")
    rows += [(f"Q2 {c} net GMV", everything.net_gmv[c], float(q02[c])) for c in q02.index]
    rows += [(f"Q7 {c} night CM per order", at_night.cm_per_order[c], q07[c]) for c in q07.index]
    out = pd.DataFrame(rows, columns=["metric", "dashboard", "sql"])
    out["match"] = (out.dashboard - out.sql).abs() < 0.01
    return out.round(2)


def main():
    tables = dashboard_data.build()
    try:
        import duckdb  # noqa: F401
        ready = (cfg.PROCESSED / "delivered_orders.csv").exists()
    except ImportError:
        ready = False
    if ready:
        result = compare_with_sql(tables["orders"])
        if not result["match"].all():
            sys.exit(result[~result["match"]].to_string(index=False))
        tables["sql_match"] = result
        print(f"{len(result)} dashboard figures match the SQL answers")
    else:
        print("SQL comparison skipped (needs duckdb and run_pipeline.py)")
        (dashboard_data.FOLDER / "sql_match.csv").unlink(missing_ok=True)
    dashboard_data.save(tables)
    print(f"{len(tables['checks'])} checks passed")
    print(f"{len(tables['orders']):,} orders written to data/dashboard")


if __name__ == "__main__":
    main()
