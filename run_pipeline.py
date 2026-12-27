"""Raw files to analysis-ready tables:  python run_pipeline.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import pandas as pd
import config as cfg
from checks import validate, validate_pipeline
from cleaning import read
from features import build_tables


def main():
    raw = read("orders")
    tables = build_tables(raw)
    orders = tables["orders_clean"]
    clean = {name: tables[name] for name in ("delivered_orders", "refund_orders", "cancelled_orders")}
    clean["test_orders"] = orders[orders.is_test]
    checks = pd.concat([validate(raw, clean), validate_pipeline(tables)], ignore_index=True)
    failed = checks[checks.result == "FAIL"]
    if len(failed):
        sys.exit(failed.to_string(index=False))      # nothing is saved if a check fails

    out = cfg.OUTPUTS / "pipeline"
    out.mkdir(parents=True, exist_ok=True)
    cfg.PROCESSED.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(cfg.PROCESSED / f"{name}.csv", index=False)

    checks.to_csv(out / "pipeline_checks.csv", index=False)
    pd.DataFrame([(name, len(t), t.shape[1]) for name, t in tables.items()],
                 columns=["table", "rows", "columns"]).to_csv(out / "table_summary.csv", index=False)

    # Money in the raw file must equal money in the clean tables plus what was removed
    money = ["gmv", "discount", "delivery_fee"]
    parts = {"raw": raw, "duplicate_copies": raw[raw.order_id.duplicated()], **clean}
    totals = pd.DataFrame({name: t[money].sum() for name, t in parts.items()}).T.round(2)
    totals.rename_axis("part").reset_index().to_csv(out / "money_reconciliation.csv", index=False)

    print(f"{len(checks)} checks passed")
    print(f"{len(tables)} tables written to data/processed")
    print(f"Store-nights since launch: {len(tables['store_nights']):,}")


if __name__ == "__main__":
    main()
