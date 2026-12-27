"""Turn raw orders into clean tables."""
import pandas as pd
import config as cfg

ID_COLUMNS = {c: "string" for c in ["order_id", "customer_id", "store_id", "rider_id"]}


def read(name, **kwargs):
    return pd.read_csv(cfg.RAW / f"{name}.csv", dtype=ID_COLUMNS, **kwargs)


def standard_city(labels):
    """Map every spelling to one of four cities. An unknown label stops the run."""
    out = labels.str.strip().str.lower().map(cfg.CITY_MAP)
    if out.isna().any():
        raise ValueError(f"Unknown city labels: {sorted(labels[out.isna()].unique())}")
    return out


def to_ist(created_at):
    """Strings ending in Z are UTC. All others are already IST."""
    is_utc = created_at.str.endswith("Z")
    parsed = pd.to_datetime(created_at.str.rstrip("Z"), format="mixed")
    return parsed.where(~is_utc, parsed + cfg.IST_OFFSET)


def normalise(raw):
    """Fix time zones and city spellings. No rows are removed."""
    out = raw.copy()
    out["created_at_ist"] = to_ist(out.created_at)
    out["city"] = standard_city(out.city)
    return out


def deduplicate(orders):
    """Keep one row per order_id. Stops if two copies disagree on any business field."""
    business = [c for c in orders.columns if c not in ("order_id", "created_at", "source_system")]
    if (orders.groupby("order_id")[business].nunique(dropna=False) > 1).any().any():
        raise ValueError("Copies of an order_id disagree")
    return orders.sort_values(["order_id", "source_system"], kind="stable").drop_duplicates("order_id")


def add_time_fields(orders):
    """Night and launch flags. A refund takes the time of the sale it reverses."""
    out = orders.copy()
    is_refund = out.status.eq("REFUNDED")
    out["parent_order_id"] = out.order_id.str.removesuffix("-R").where(is_refund)
    sale_time = out[out.status.eq("DELIVERED")].set_index("order_id").created_at_ist
    out["analysis_time_ist"] = out.created_at_ist.where(~is_refund, out.parent_order_id.map(sale_time))
    out["is_night_order"] = out.analysis_time_ist.dt.hour < cfg.NIGHT_END_HOUR
    out["is_post_launch"] = out.analysis_time_ist >= cfg.LAUNCH
    return out


def split(orders):
    """Delivered, refunds, cancelled and test orders as separate tables."""
    real = orders[~orders.is_test]
    return {"delivered_orders": real[real.status == "DELIVERED"],
            "refund_orders": real[real.status == "REFUNDED"],
            "cancelled_orders": real[real.status == "CANCELLED"],
            "test_orders": orders[orders.is_test]}


def build(raw):
    """Raw rows to the four clean tables."""
    return split(add_time_fields(deduplicate(normalise(raw))))
