"""The three bonus analyses (needs only data/dashboard):  python run_bonus.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

import config as cfg
import daytime
import forecast
from answers import markdown

DATA = ROOT / "data" / "dashboard"


def main():
    orders = pd.read_csv(DATA / "orders.csv.gz", parse_dates=["order_date"])
    nights = pd.read_csv(DATA / "store_nights.csv")
    tables = {**daytime.build(orders), **forecast.build(orders, nights)}
    for name, table in tables.items():
        table.to_csv(DATA / f"{name}.csv", index=False, float_format="%.6f")

    cfg.REPORTS.mkdir(exist_ok=True)
    effects = pd.read_csv(DATA / "effects.csv").set_index("metric").loc["Day orders per user"]
    best = tables["forecast_models"].model[0]
    total = tables["forecast_daily"].forecast.sum()
    report = [
        "# Bonus analyses",
        "## Do night users order more during the day too?",
        "Customers with at least one order before launch. Values are day orders per customer per week.",
        markdown(tables["daytime_groups"].round(3)),
        markdown(tables["daytime_estimates"].round(3)),
        "These are associations: customers chose to order at night. The only randomised evidence is the "
        f"fee test, where free night delivery changed day orders per user by {effects.lift_pct:+.2f}% "
        f"(p = {effects.p_value:.2f}).",
        "## Night demand, next 4 weeks",
        "Backtest on unseen nights (lower is better):",
        markdown(tables["forecast_models"].round(2)),
        f"Chosen: **{best}**, {total:,.0f} night orders in 28 days. The 80% range on each night comes from "
        "past forecast errors. It covers the 28 days after the last order in the data.",
        markdown(tables["forecast_city"].round(1)),
        "Limits: 56 nights of history, no holidays, weather or marketing, and a launch-week spike.",
    ]
    (cfg.REPORTS / "bonus.md").write_text("\n\n".join(report) + "\n", encoding="utf-8")
    print(tables["daytime_estimates"].round(3).to_string(index=False))
    print(tables["forecast_models"].round(2).to_string(index=False))
    print(tables["forecast_city"].round(1).to_string(index=False))
    print(f"28-day forecast: {total:,.0f} night orders\nReport: reports/bonus.md")


if __name__ == "__main__":
    main()
