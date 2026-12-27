"""Pass/fail checks on the clean tables, and integrity checks against the other files."""
import pandas as pd
import config as cfg
from cleaning import read, standard_city


def validate(raw, tables):
    d, r = tables["delivered_orders"], tables["refund_orders"]
    every = pd.concat(tables.values())
    sales = d.set_index("order_id")
    refunded = -r.groupby("parent_order_id").gmv.sum()
    money = ["gmv", "discount", "delivery_fee"]
    copies = raw[raw.order_id.duplicated()]      # the extra rows removed
    results = {
        "order_id is unique": every.order_id.is_unique,
        "rows reconcile to the raw file": len(every) + len(copies) == len(raw),
        "money reconciles to the raw file": ((raw[money].sum() - every[money].sum()
                                             - copies[money].sum()).abs() < 1).all(),
        "no test orders in delivered": not d.is_test.any(),
        "no missing delivery time on delivered orders": d.delivered_minutes.notna().all(),
        "exactly four cities": d.city.nunique() == 4,
        "every refund has a delivered sale": r.parent_order_id.isin(d.order_id).all(),
        "no refund exceeds its sale": (refunded <= sales.gmv.reindex(refunded.index) + 0.01).all(),
        "no night orders before launch": not (d.is_night_order & ~d.is_post_launch).any(),
    }
    return pd.DataFrame({"check": results.keys(),
                         "result": ["PASS" if ok else "FAIL" for ok in results.values()]})


def integrity(tables):
    """Problems beyond the ones the brief names. Each value is a count of bad rows."""
    d = tables["delivered_orders"]
    bad = {}
    for name in ("stores", "riders", "customers"):
        single = name[:-1]
        city = d[f"{single}_id"].map(standard_city(read(name).set_index(f"{single}_id").city))
        bad[f"{single}_id missing from {name}.csv"] = city.isna().sum()
        bad[f"order city differs from {single} city"] = (city.notna() & (city != d.city)).sum()
    signup = read("customers", parse_dates=["signup_date"]).set_index("customer_id").signup_date
    stores = read("stores")
    night_stores = stores[stores.night_enabled].store_id
    bad["order placed before customer signup"] = (d.created_at_ist.dt.normalize() < d.customer_id.map(signup)).sum()
    bad["night order at a store not enabled for night"] = (d.is_night_order & ~d.store_id.isin(night_stores)).sum()
    bad["same customer, store, value and time under two order_ids"] = d.duplicated(
        ["customer_id", "store_id", "gmv", "created_at_ist"]).sum()
    bad["delivered order with GMV of zero or less"] = (d.gmv <= 0).sum()
    bad["delivered order with discount above GMV"] = (d.discount > d.gmv).sum()
    return pd.DataFrame({"check": bad.keys(), "bad_rows": [int(v) for v in bad.values()]})


def validate_pipeline(tables):
    """Checks on the tables that the margin and experiment analysis will rely on."""
    d, nights = tables["delivered_orders"], tables["store_nights"]
    stores, experiment = tables["stores_clean"], tables["experiment_assignment_clean"]
    night = d[d.is_night_order & d.is_post_launch]
    fee = night.groupby("experiment_group").delivery_fee
    results = {
        "one experiment group per customer": experiment.customer_id.is_unique,
        "every delivered order has an experiment group": d.experiment_group.notna().all(),
        "free-delivery group paid no night fee": fee.max()["free_delivery"] == 0,
        "control group paid the night fee": fee.min()["control"] > 0,
        "every delivered order has an hour band": d.hour_band.notna().all(),
        "net GMV is never negative": (d.net_gmv >= -0.01).all(),
        "store-night grid is complete": len(nights) == stores.night_enabled.sum() * nights.order_date_ist.nunique(),
        "store-night orders equal night orders": nights.night_orders.sum() == len(night),
    }
    return pd.DataFrame({"check": results.keys(),
                         "result": ["PASS" if ok else "FAIL" for ok in results.values()]})
