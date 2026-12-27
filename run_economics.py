"""Unit economics from GMV to contribution (M2):  python run_economics.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import config as cfg
import economics
from features import load_costs
from run_sql import connect


def main():
    con = connect()                                   # also sets the working folder
    query = lambda path: con.execute((ROOT / path).read_text(encoding="utf-8")).df()
    t = {path.stem: query(path) for path in sorted((ROOT / "sql/economics").glob("*.sql"))}

    costs = load_costs()
    night = t["statement"].set_index("period").loc["night"]
    free_orders, fee = con.execute("""
        SELECT count(*) FILTER (experiment_group = 'free_delivery' AND delivery_fee = 0),
               max(delivery_fee) FILTER (experiment_group = 'control')
        FROM order_contribution JOIN experiment USING (customer_id) WHERE is_night""").fetchone()

    t["day_night_gap"] = economics.day_night_gap(t["statement"])
    t["breakeven"] = economics.breakeven(night, costs)
    t["scenarios"] = economics.scenarios(night, t["by_store"], free_orders, float(fee))
    t["uncertainty"] = economics.uncertainty(con)
    total_store_cost = con.execute("SELECT sum(store_cost) FROM store_nights").fetchone()[0]
    t["checks"] = economics.reconcile(t["statement"], t["by_hour_band_city"], t["by_store"],
                                      query("sql/questions/q06_contribution_margin.sql"), total_store_cost)

    failed = t["checks"][t["checks"].result == "FAIL"]
    if len(failed):
        sys.exit(failed.to_string(index=False))

    out = cfg.OUTPUTS / "unit_economics"
    out.mkdir(parents=True, exist_ok=True)
    for name, frame in t.items():
        frame.round(2).to_csv(out / f"{name}.csv", index=False)
    cfg.REPORTS.mkdir(exist_ok=True)
    economics.figures(t["day_night_gap"], t["statement"], t["by_hour"], cfg.REPORTS / "figures")
    economics.write_report(t)

    print(f"{len(t['checks'])} reconciliation checks passed")
    print("Report: reports/unit_economics.md")


if __name__ == "__main__":
    main()
