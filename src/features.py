"""Analysis-ready tables: the clean orders plus every column later analysis needs."""
import json
import pandas as pd
import config as cfg
from cleaning import add_time_fields, deduplicate, normalise, read, split, standard_city


def add_features(orders, experiment):
    """Calendar, refund, delivery and experiment columns."""
    out = orders.copy()
    delivered = out.status.eq("DELIVERED")
    t = out.analysis_time_ist
    out["order_date_ist"] = t.dt.normalize()
    out["week_start"] = out.order_date_ist - pd.to_timedelta(t.dt.dayofweek, unit="D")
    out["order_hour_ist"] = t.dt.hour
    bands = {hour: name for name, hours in cfg.HOUR_BANDS.items() for hour in hours}
    out["hour_band"] = t.dt.hour.map(bands)

    refunds = out[out.status.eq("REFUNDED")].groupby("parent_order_id").gmv.sum()   # negative values
    out["refund_amount"] = (-out.order_id.map(refunds).fillna(0)).where(delivered)
    out["net_gmv"] = out.gmv - out.refund_amount

    out["delivery_delay_minutes"] = (out.delivered_minutes - out.promised_minutes).where(delivered)
    out["is_on_time"] = (out.delivery_delay_minutes <= 0).astype("boolean").where(delivered)

    group = experiment.set_index("customer_id").experiment_group
    out["experiment_group"] = out.customer_id.map(group)
    return out


def load_costs():
    return json.loads((cfg.RAW / "cost_sheet.json").read_text())


def store_nights(delivered, stores):
    """Every night-enabled store x every night since launch, including nights with no orders."""
    nights = pd.date_range(cfg.LAUNCH, delivered.order_date_ist.max(), freq="D")
    grid = (stores[stores.night_enabled][["store_id", "city"]]
            .merge(pd.DataFrame({"order_date_ist": nights}), how="cross"))
    night = delivered[delivered.is_night_order & delivered.is_post_launch]
    counts = night.groupby(["store_id", "order_date_ist"]).size().rename("night_orders").reset_index()
    out = grid.merge(counts, on=["store_id", "order_date_ist"], how="left", validate="one_to_one")
    out["night_orders"] = out.night_orders.fillna(0).astype(int)
    out["store_cost"] = load_costs()["night_store_cost_per_store_per_night_inr"]
    return out


def build_tables(raw):
    """Every processed table, keyed by file name."""
    tables = {"customers_clean": read("customers", parse_dates=["signup_date"]),
              "stores_clean": read("stores"), "riders_clean": read("riders"),
              "experiment_assignment_clean": read("experiment_assignment", parse_dates=["assigned_at"])}
    for name in ("customers_clean", "stores_clean", "riders_clean"):
        tables[name]["city"] = standard_city(tables[name].city)

    orders = add_features(add_time_fields(deduplicate(normalise(raw))), tables["experiment_assignment_clean"])
    parts = split(orders)
    parts.pop("test_orders")                  # test rows stay only in orders_clean, flagged is_test
    tables["orders_clean"] = orders
    tables.update(parts)
    tables["store_nights"] = store_nights(parts["delivered_orders"], tables["stores_clean"])
    return tables
