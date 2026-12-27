"""The dashboard's metric definitions, in one place."""
import pandas as pd

SUMS = ["gmv", "discount", "net_gmv", "delivery_fee", "net_revenue",
        "rider_cost", "packaging_cost", "store_cost", "contribution"]


def select(d, weeks, cities, bands, groups):
    keep = d.week_start.between(*weeks)
    for column, chosen in (("city", cities), ("hour_band", bands), ("experiment_group", groups)):
        if chosen:                                    # nothing chosen means everything
            keep &= d[column].isin(chosen)
    return d[keep]


def breakdown(d, by):
    """Totals and ratios for each value of one or more columns."""
    g = d.groupby(by, observed=True)
    out = g[SUMS].sum()
    out["orders"] = g.size()
    out["aov"] = out.gmv / out.orders
    out["cm_per_order"] = out.contribution / out.orders
    out["on_time"] = 100 * g.is_on_time.mean()
    out["refund_rate"] = 100 * (out.gmv - out.net_gmv) / out.gmv
    return out.reset_index()


def kpis(d):
    """The same figures for a whole selection, plus customer figures. None if nothing is selected."""
    n = len(d)
    if n == 0:
        return None
    k = d[SUMS].sum().to_dict()
    per_customer = d.customer_id.value_counts()
    per_customer = per_customer[per_customer > 0]
    k.update(orders=n, aov=k["gmv"] / n, cm_per_order=k["contribution"] / n,
             on_time=100 * d.is_on_time.mean(), refund_rate=100 * (k["gmv"] - k["net_gmv"]) / k["gmv"],
             customers=len(per_customer), repeat_rate=100 * (per_customer >= 2).mean(),
             night_share=100 * d.is_night.mean())
    return k


def store_scorecard(orders, store_nights, weeks, cities):
    """Night orders per store-night against the number needed to cover the store cost."""
    s = store_nights[store_nights.week_start.between(*weeks)]
    night = orders[orders.is_night & orders.week_start.between(*weeks)]
    if cities:
        s, night = s[s.city.isin(cities)], night[night.city.isin(cities)]
    if night.empty:
        return pd.DataFrame()
    cost = s.groupby(["store_id", "city"], observed=True).agg(nights=("store_cost", "size"),
                                                              store_cost=("store_cost", "sum"))
    money = night.assign(before_store=night.contribution + night.store_cost).groupby(
        "store_id", observed=True).agg(night_orders=("before_store", "size"), before_store=("before_store", "sum"))
    out = cost.reset_index().join(money, on="store_id").fillna({"night_orders": 0, "before_store": 0})
    out["orders_per_night"] = out.night_orders / out.nights
    out["breakeven_orders_per_night"] = (out.store_cost / out.nights) / (out.before_store / out.night_orders)
    out["total_contribution"] = out.before_store - out.store_cost
    out["cm_per_order"] = out.total_contribution / out.night_orders
    return out.sort_values("total_contribution")


WATCH_AT = 0.8      # a judgement call: within 20% of break-even volume is worth one more try


def store_actions(score):
    """Keep, watch or review each night store, from how close it is to break-even volume."""
    reached = score.orders_per_night / score.breakeven_orders_per_night
    action = pd.Series("Review for closure", index=score.index)
    action[reached >= WATCH_AT] = "Watch: 30-day target"
    action[score.total_contribution >= 0] = "Keep open"
    gap = (score.breakeven_orders_per_night - score.orders_per_night).clip(lower=0)
    return score.assign(action=action, extra_orders_needed=gap)


def rupees(value, short=False):
    if pd.isna(value):
        return "–"
    sign = "−" if value < 0 else ""
    value = abs(value)
    if short and value >= 1e7:
        return f"{sign}₹{value / 1e7:,.2f} Cr"
    if short and value >= 1e5:
        return f"{sign}₹{value / 1e5:,.2f} L"
    return f"{sign}₹{value:,.2f}"


def gap_steps(night, day):
    """Per-order steps that take a day order's contribution to a night order's."""
    lines = {"Goods margin": lambda k: (k["net_revenue"] - k["delivery_fee"]) / k["orders"],
             "Delivery fee": lambda k: k["delivery_fee"] / k["orders"],
             "Rider cost": lambda k: -k["rider_cost"] / k["orders"],
             "Packaging": lambda k: -k["packaging_cost"] / k["orders"],
             "Store cost": lambda k: -k["store_cost"] / k["orders"]}
    return pd.DataFrame([(name, f(night) - f(day)) for name, f in lines.items()], columns=["line", "change"])


def store_actions(scorecard):
    """Keep, watch or close each night store. The 85% line for "watch" is a judgement call."""
    reach = scorecard.orders_per_night / scorecard.breakeven_orders_per_night
    action = pd.Series("Close or fix", index=scorecard.index)
    action[reach >= 0.85] = "Watch"
    action[scorecard.total_contribution >= 0] = "Keep"
    return scorecard.assign(reach_pct=100 * reach, action=action)
