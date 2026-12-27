"""Free delivery versus control (M4):  python run_experiment.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import config as cfg
import experiment as ex
import experiment_report
from run_sql import connect


def main():
    con = connect()
    query = lambda name: con.execute((ROOT / "sql/experiment" / f"{name}.sql").read_text(encoding="utf-8")).df()
    customers, weekly = query("customer_metrics"), query("weekly_orders")
    fee = con.execute("""SELECT max(delivery_fee) FROM fact_orders JOIN experiment USING (customer_id)
                         WHERE is_night AND experiment_group = 'control'""").fetchone()[0]

    panel = ex.weekly_panel(customers, weekly)
    t = {"balance": ex.balance(customers), "effects": ex.effects(customers), "cuped": ex.cuped(customers),
         "city": ex.by_city(customers), "economics": ex.economics(customers, panel, float(fee))}
    t["weekly"], t["periods"] = ex.novelty(panel)

    # Two safety checks before anything is published
    q12 = con.execute((ROOT / "sql/questions/q12_experiment_frequency.sql").read_text(encoding="utf-8")).df()
    lift = t["effects"].set_index("metric").lift_pct["Night orders per user"]
    if abs(lift - q12.set_index("experiment_group").lift_pct["free_delivery"]) > 0.01:
        sys.exit("Lift does not match question 12")
    if t["balance"].p_value.iloc[0] < 0.001:
        sys.exit("Sample ratio mismatch: do not read the results")

    out = cfg.OUTPUTS / "experiment"
    out.mkdir(parents=True, exist_ok=True)
    for name, frame in t.items():
        frame.to_csv(out / f"{name}.csv", index=False, float_format="%.6g")
    cfg.REPORTS.mkdir(exist_ok=True)
    ex.figure(t["weekly"], cfg.REPORTS / "figures" / "weekly_lift.png")
    experiment_report.write(t)

    print(f"Lift in night orders per user: {lift:.2f}% (matches question 12)")
    print("Report: reports/experiment.md")


if __name__ == "__main__":
    main()
