"""Second, independent implementation of all 12 answers: raw files and pandas only.
It shares no code and no cleaned file with the pipeline, so it checks cleaning as well as SQL."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
LAUNCH = pd.Timestamp("2026-09-28")


def load_delivered():
    raw = pd.read_csv(RAW / "orders.csv")
    utc = raw.created_at.str[-1] == "Z"
    t = pd.to_datetime(raw.created_at.str.replace("Z", ""), format="mixed")
    raw["t"] = t + pd.to_timedelta(np.where(utc, 330, 0), unit="min")
    key = raw.city.str.strip().str.lower().str[:3]
    raw["town"] = key.map({"mum": "Mumbai", "bom": "Mumbai", "ben": "Bengaluru", "ban": "Bengaluru",
                           "blr": "Bengaluru", "gur": "Gurugram", "hyd": "Hyderabad"})
    assert raw.town.notna().all()
    u = raw.groupby("order_id", as_index=False).first()
    u = u[~u.is_test]
    refunds = u[u.status == "REFUNDED"]
    refunded = -refunds.groupby(refunds.order_id.str.split("-").str[0]).gmv.sum()
    d = u[u.status == "DELIVERED"].copy()
    d["refunded"] = d.order_id.map(refunded).fillna(0)
    return raw, d


def pandas_answers():
    raw, d = load_delivered()
    exp = pd.read_csv(RAW / "experiment_assignment.csv")
    stores = pd.read_csv(RAW / "stores.csv")
    k = json.loads((RAW / "cost_sheet.json").read_text())
    rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order

    s = d[d.t >= LAUNCH].copy()
    s["period"] = np.where(s.t.dt.hour < 4, "night", "day")
    s["margin"] = (k["gross_margin_on_goods"] * (s.gmv - s.discount) + s.delivery_fee
                   - s.t.dt.hour.map(rider) - k["packaging_cost_per_order"])
    s["on_time"] = s.delivered_minutes <= s.promised_minutes
    night = s[s.period == "night"]
    nights = (s.t.max().normalize() - LAUNCH).days + 1
    night_stores = stores[stores.night_enabled].city.value_counts()   # stores.csv cities are clean
    store_cost = night_stores * k["night_store_cost_per_store_per_night_inr"] * nights
    g = s.groupby("period")
    cm = g.margin.sum()
    cm["night"] -= store_cost.sum()
    per_customer = night.customer_id.value_counts()
    city_cm = (night.groupby("town").margin.sum() - store_cost) / night.town.value_counts()
    per_user = per_customer.reindex(exp.customer_id, fill_value=0)
    per_group = per_user.groupby(exp.experiment_group.values).mean()
    order = ["night", "day"]

    return {
        "q01": [len(d)],
        "q02": (s.gmv - s.refunded).groupby(s.town).sum().sort_values(ascending=False).tolist(),
        "q03": [100 * len(night) / len(s)],
        "q04": g.gmv.mean()[order].tolist(),
        "q05": (100 * g.on_time.mean())[order].tolist(),
        "q06": (cm / g.size())[order].tolist(),
        "q07": city_cm.sort_values().tolist(),
        "q08": [100 * (per_customer >= 2).mean()],
        "q09": (100 * g.refunded.sum() / g.gmv.sum())[order].tolist(),
        "q10": [len(raw) - raw.order_id.nunique()],
        "q11": [(raw.created_at.str[-1] == "Z").sum()],
        "q12": per_group[["control", "free_delivery"]].tolist(),
    }


SQL_COLUMN = {"q01": "delivered_orders", "q02": "net_gmv", "q03": "night_share_pct", "q04": "aov",
              "q05": "on_time_pct", "q06": "cm_per_order", "q07": "cm_per_night_order",
              "q08": "night_repeat_rate_pct", "q09": "refund_rate_pct", "q10": "duplicate_rows_removed",
              "q11": "utc_rows", "q12": "night_orders_per_user"}


def compare(sql):
    rows = []
    for q, expected in pandas_answers().items():
        got = sql[q][SQL_COLUMN[q]].astype(float).tolist()
        ok = len(got) == len(expected) and np.allclose(got, expected, atol=0.006, rtol=0)
        rows.append((q, " | ".join(f"{v:.4f}" for v in got), " | ".join(f"{v:.4f}" for v in expected), bool(ok)))
    lift = sql["q12"].set_index("experiment_group").lift_pct["free_delivery"]
    control, free = pandas_answers()["q12"]
    expected = 100 * (free / control - 1)
    rows.append(("q12_lift", f"{lift:.4f}", f"{expected:.4f}", bool(abs(lift - expected) <= 0.006)))
    return pd.DataFrame(rows, columns=["question", "sql", "pandas", "match"])
