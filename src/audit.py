"""Evidence for each cleaning decision."""
import pandas as pd
import config as cfg
from cleaning import standard_city, to_ist


def issue_summary(raw, tables):
    """Requirement M1: issue, rows affected, fix, and count before and after."""
    unique = raw.drop_duplicates("order_id")      # safe: deduplicate() proves copies agree
    utc = raw.created_at.str.endswith("Z")
    odd_city = ~raw.city.isin(cfg.CITY_MAP.values())
    test = raw.is_test
    refund = raw.status.eq("REFUNDED") & ~test
    cancelled = raw.status.eq("CANCELLED") & ~test
    rows = [
        ("Duplicate order rows", len(raw) - len(unique), "Keep one row per order_id", len(raw), len(unique)),
        ("UTC timestamps (raw rows)", utc.sum(), "Add 5h30m", utc.sum(), 0),
        ("Non-standard city spellings (raw rows)", odd_city.sum(), "Map to 4 cities",
         raw.city.nunique(), standard_city(raw.city).nunique()),
        ("Test orders (raw rows)", test.sum(), "Exclude", int(unique.is_test.sum()), 0),
        ("Refund rows, negative GMV (raw rows)", refund.sum(), "Separate and link to the sale",
         len(tables["refund_orders"]), 0),
        ("Cancelled rows, non-test (raw rows)", cancelled.sum(), "Exclude from delivered",
         len(tables["cancelled_orders"]), 0),
    ]
    out = pd.DataFrame(rows, columns=["issue", "raw_rows_affected", "fix", "count_before", "count_after"])
    return out.astype({"raw_rows_affected": int, "count_before": int})


def row_waterfall(raw, tables):
    removed = [("Raw rows", 0), ("Remove duplicate copies", len(raw) - raw.order_id.nunique()),
               ("Remove test orders", len(tables["test_orders"])),
               ("Separate refunds", len(tables["refund_orders"])),
               ("Separate cancelled", len(tables["cancelled_orders"]))]
    out = pd.DataFrame(removed, columns=["step", "rows_removed"])
    out["rows_left"] = len(raw) - out.rows_removed.cumsum()
    return out


def missing_values(raw):
    """Blank cells per column, split by status, so each gap has an explanation."""
    blank = raw.isna().groupby(raw.status).sum().T
    blank = blank[blank.sum(axis=1) > 0]
    meaning = {"promo_code": "No promo used. Left blank.",
               "delivered_minutes": "Never delivered (cancelled) or a refund row. Not imputed."}
    out = blank.rename_axis("column").reset_index()
    out["how_handled"] = out.column.map(meaning)
    return out


def dedup_methods(raw):
    """Why a plain drop_duplicates() is not enough."""
    business = [c for c in raw.columns if c not in ("created_at", "source_system")]
    return pd.DataFrame([
        ("drop_duplicates() on every column", raw.duplicated().sum()),
        ("Ignore timestamp and source, cities as typed", raw.duplicated(business).sum()),
        ("One row per order_id, after checking copies agree", raw.duplicated("order_id").sum()),
    ], columns=["method", "duplicate_rows_found"])


def city_labels(raw):
    """Every raw spelling, quoted so that trailing spaces are visible."""
    out = raw.city.value_counts().rename_axis("raw_label").reset_index(name="raw_rows")
    out["maps_to"] = standard_city(out.raw_label)
    out["raw_label"] = out.raw_label.map(repr)
    return out.sort_values(["maps_to", "raw_rows"], ascending=[True, False])


def headline(rows, convert_utc=True):
    """Headline figures for one version of the data."""
    d = rows[rows.status == "DELIVERED"]
    t = to_ist(d.created_at) if convert_utc else pd.to_datetime(d.created_at.str.rstrip("Z"), format="mixed")
    post = t >= cfg.LAUNCH
    night = post & (t.dt.hour < cfg.NIGHT_END_HOUR)
    return {"delivered_orders": len(d),
            "night_share_pct": round(100 * night.sum() / post.sum(), 2),
            "night_aov": round(d.gmv[night].mean(), 2),
            "day_aov": round(d.gmv[post & ~night].mean(), 2)}


def cleaning_impact(raw):
    """Switch one fix off at a time and see what moves."""
    unique = raw.drop_duplicates("order_id")
    clean = unique[~unique.is_test]
    versions = {"All fixes applied": headline(clean),
                "UTC not converted to IST": headline(clean, convert_utc=False),
                "Duplicates kept": headline(raw[~raw.is_test]),
                "Test orders kept": headline(unique)}
    out = pd.DataFrame(versions).T.rename_axis("scenario").reset_index()
    return out.astype({"delivered_orders": int})
