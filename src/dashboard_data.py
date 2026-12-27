"""Builds every table the dashboard reads. Pandas only, so it is an independent check on the SQL.

The dashboard itself never recalculates business rules: it filters these rows and adds them up.
"""
import pandas as pd

import config as cfg
import economics
import experiment as ex
from cleaning import read
from features import build_tables, load_costs

FOLDER = cfg.ROOT / "data" / "dashboard"


def add_economics(delivered, store_nights):
    """Net revenue, rider, packaging, store cost and contribution for every delivered order.

    A store-night's cost is shared equally by the night orders of that store on that night.
    """
    costs = load_costs()
    rider = pd.read_csv(cfg.RAW / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
    d = delivered.copy()
    d["net_revenue"] = costs["gross_margin_on_goods"] * (d.gmv - d.discount) + d.delivery_fee
    d["rider_cost"] = d.order_hour_ist.map(rider)
    d["packaging_cost"] = costs["packaging_cost_per_order"]
    share = store_nights.set_index(["store_id", "order_date_ist"])
    share = (share.store_cost / share.night_orders).rename("store_cost")   # infinite if no orders
    d = d.join(share, on=["store_id", "order_date_ist"])
    d["store_cost"] = d.store_cost.where(d.is_night_order & d.is_post_launch, 0.0).fillna(0.0)
    d["contribution"] = d.net_revenue - d.rider_cost - d.packaging_cost - d.store_cost
    return d


def order_table(d):
    """One row per delivered order, with only the columns the dashboard needs."""
    out = d.rename(columns={"order_date_ist": "order_date", "order_hour_ist": "order_hour",
                            "is_night_order": "is_night"})
    out["delay_minutes"] = out.delivery_delay_minutes.astype(int)
    out["is_on_time"] = out.is_on_time.astype(bool)
    columns = ["order_id", "customer_id", "store_id", "city", "order_date", "order_hour", "experiment_group",
               "is_night", "is_post_launch", "is_on_time", "delay_minutes", "gmv", "discount", "delivery_fee",
               "net_gmv", "net_revenue", "rider_cost", "packaging_cost", "store_cost", "contribution"]
    return out[columns].sort_values(["order_date", "order_id"])


def statement(d):
    """GMV down to contribution, night and day, since launch."""
    post = d[d.is_post_launch].assign(period=lambda x: x.is_night_order.map({True: "night", False: "day"}))
    post["net_merchandise"] = post.gmv - post.discount
    post["goods_margin"] = post.net_revenue - post.delivery_fee
    post["delivery_fees"] = post.delivery_fee
    sums = ["gmv", "discount", "net_merchandise", "goods_margin", "delivery_fees", "net_revenue",
            "rider_cost", "packaging_cost", "store_cost", "contribution"]
    g = post.groupby("period")
    out = g[sums].sum()
    out.insert(0, "orders", g.size())
    return out.loc[["night", "day"]].reset_index()


def customer_table(d, customers, assignment):
    """One row per ASSIGNED customer, zeros included (same definitions as sql/experiment)."""
    d = d.assign(before_store=d.net_revenue - d.rider_cost - d.packaging_cost)
    pre, post = d[~d.is_post_launch], d[d.is_post_launch]
    night, day = post[post.is_night_order], post[~post.is_night_order]
    by = lambda t: t.groupby("customer_id")
    columns = {"pre_orders": by(pre).size(), "pre_gmv": by(pre).gmv.sum(),
               "night_orders": by(night).size(), "night_gmv": by(night).gmv.sum(),
               "night_contribution": by(night).before_store.sum(),
               "day_orders": by(day).size(), "all_contribution": by(post).before_store.sum()}
    out = assignment[["customer_id", "experiment_group"]].merge(
        customers[["customer_id", "city", "signup_date"]], on="customer_id", validate="one_to_one")
    out["signup_month"] = out.signup_date.dt.strftime("%Y-%m")
    for name, values in columns.items():
        out[name] = out.customer_id.map(values).fillna(0)
    out["converted"] = (out.night_orders > 0).astype(int)
    return out.sort_values("customer_id").reset_index(drop=True)


def experiment_tables(d, customers):
    night = d[d.is_post_launch & d.is_night_order]
    week = (night.order_date_ist - cfg.LAUNCH).dt.days // 7 + 1
    weekly = night.assign(week=week).groupby(["customer_id", "week"]).size().rename("orders").reset_index()
    panel = ex.weekly_panel(customers, weekly)
    fee = night.loc[night.experiment_group == ex.CONTROL, "delivery_fee"].max()
    effects = ex.effects(customers)
    lift_by_week, periods = ex.novelty(panel)
    per_week = (panel.groupby("experiment_group")[list(range(1, 9))].mean().T
                .rename_axis("week").reset_index())

    # Incremental money = difference per assigned user x number of free-delivery users
    n_free = int((customers.experiment_group == ex.FREE).sum())
    day = customers.assign(day_contribution=customers.all_contribution - customers.night_contribution)
    rows = []
    for name, column in [("Night", "night_contribution"), ("Day", "day_contribution"),
                         ("All hours", "all_contribution")]:
        r = ex.compare(*ex.arms(day, column))
        rows.append({"period": name, "incremental_rs": r["difference"] * n_free,
                     "ci_low_rs": r["ci_low"] * n_free, "ci_high_rs": r["ci_high"] * n_free,
                     "p_value": r["p_value"]})

    # Night order lift needed for the waived fee to pay for itself
    per_order = night.assign(m=night.net_revenue - night.rider_cost - night.packaging_cost
                             ).groupby("experiment_group").m.mean()
    orders_lift = effects.set_index("metric").lift_pct["Night orders per user"]
    summary = pd.DataFrame([{
        "assigned": len(customers), "free_users": n_free, "control_users": len(customers) - n_free,
        "observed_lift_pct": orders_lift,
        "breakeven_lift_pct": 100 * (per_order[ex.CONTROL] / per_order[ex.FREE] - 1),
        "margin_per_order_control": per_order[ex.CONTROL], "margin_per_order_free": per_order[ex.FREE]}])
    return {"effects": effects, "weekly_lift": lift_by_week, "periods": periods, "weekly_orders": per_week,
            "balance": ex.balance(customers), "city_effects": ex.by_city(customers),
            "incremental": pd.DataFrame(rows), "experiment_summary": summary,
            "fee_fit": ex.economics(customers, panel, float(fee))}


def fee_scenarios(customers, store_cost):
    """Night profit under three fee policies, using the randomised per-user figures."""
    per_user = customers.groupby("experiment_group").night_contribution.mean()
    actual = customers.night_contribution.sum()
    rows = [("Nobody gets free delivery", per_user[ex.CONTROL] * len(customers)),
            ("As run (half free)", actual),
            ("Everybody gets free delivery", per_user[ex.FREE] * len(customers))]
    out = pd.DataFrame(rows, columns=["policy", "before_store_cost_rs"])
    out["store_cost_rs"] = store_cost
    out["night_contribution_rs"] = out.before_store_cost_rs - store_cost
    return out


def build():
    """Every dashboard table, keyed by file name. Stops if the totals do not reconcile."""
    from checks import validate, validate_pipeline

    raw = read("orders")
    tables = build_tables(raw)
    clean = {name: tables[name] for name in ("delivered_orders", "refund_orders", "cancelled_orders")}
    clean["test_orders"] = tables["orders_clean"][tables["orders_clean"].is_test]
    checks = pd.concat([validate(raw, clean), validate_pipeline(tables)], ignore_index=True)

    nights = tables["store_nights"]
    d = add_economics(tables["delivered_orders"], nights)
    post = d[d.is_post_launch]
    night = post[post.is_night_order]
    money = statement(d)
    totals = money.set_index("period")
    total_store_cost = nights.store_cost.sum()
    checks.loc[len(checks)] = ["every store-night cost is allocated to an order",
                               "PASS" if abs(night.store_cost.sum() - total_store_cost) < 1 else "FAIL"]
    steps = totals.goods_margin + totals.delivery_fees - totals.rider_cost - totals.packaging_cost - totals.store_cost
    checks.loc[len(checks)] = ["statement lines add up to contribution",
                               "PASS" if (steps - totals.contribution).abs().max() < 1 else "FAIL"]
    if (checks.result != "PASS").any():
        raise ValueError("Checks failed:\n" + checks[checks.result != "PASS"].to_string(index=False))

    costs = load_costs()
    night_row = totals.loc["night"]
    stores = (night.assign(before=night.net_revenue - night.rider_cost - night.packaging_cost)
              .groupby(["store_id", "city"]).agg(total_contribution=("contribution", "sum")).reset_index())
    free_orders = int(((night.experiment_group == ex.FREE) & (night.delivery_fee == 0)).sum())
    fee = night.loc[night.experiment_group == ex.CONTROL, "delivery_fee"].max()
    by_night = night.groupby(["order_date_ist", "city"]).contribution.agg(n="size", total="sum").reset_index()
    customers = customer_table(d, tables["customers_clean"], tables["experiment_assignment_clean"])

    return {
        "orders": order_table(d),
        "store_nights": nights[["store_id", "city", "order_date_ist", "night_orders", "store_cost"]],
        "statement": money,
        "breakeven": economics.breakeven(night_row, costs),
        "scenarios": economics.scenarios(night_row, stores, free_orders, float(fee)),
        "fee_scenarios": fee_scenarios(customers, total_store_cost),
        "uncertainty": economics.resample_nights(by_night.rename(columns={"order_date_ist": "order_date"})),
        "checks": checks,
        **experiment_tables(d, customers),
        **quality_tables(raw, clean),
    }


def quality_tables(raw, clean):
    import audit
    return {"issues": audit.issue_summary(raw, clean), "waterfall": audit.row_waterfall(raw, clean),
            "city_labels": audit.city_labels(raw), "fix_impact": audit.cleaning_impact(raw)}


def save(tables):
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        if name == "orders":            # mtime=0 keeps the file identical between runs
            table.to_csv(FOLDER / "orders.csv.gz", index=False, float_format="%.6f",
                         compression={"method": "gzip", "compresslevel": 9, "mtime": 0})
        else:
            table.to_csv(FOLDER / f"{name}.csv", index=False)
