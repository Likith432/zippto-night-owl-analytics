"""Bonus 1: do night users also order more during the day?

Comparing night users with everyone else is unfair: people who order a lot are more likely to try
night delivery at all. So there are three steps, each removing more of that bias, and then the
randomised test as the only causal evidence.
"""
import numpy as np
import pandas as pd
from scipy import stats

import config as cfg

PRE_WEEKS, POST_WEEKS = 8, 8
USER, OTHER = "night_user", "other"


def customer_days(orders):
    """One row per customer who ordered BEFORE launch: weekly day orders before and after."""
    pre = orders[~orders.is_post_launch].groupby("customer_id", observed=True).size()
    post = orders[orders.is_post_launch]
    day = post[~post.is_night].groupby("customer_id", observed=True).size()
    night = post[post.is_night].groupby("customer_id", observed=True).size()
    out = pd.DataFrame({"pre_orders": pre})
    out["pre"] = out.pre_orders / PRE_WEEKS
    out["post"] = day.reindex(out.index).fillna(0) / POST_WEEKS
    out["change"] = out.post - out.pre
    out["group"] = np.where(out.index.isin(night.index), USER, OTHER)
    return out


def _difference(a, b):
    res = stats.ttest_ind(a, b, equal_var=False)
    ci = res.confidence_interval()
    return a.mean() - b.mean(), ci.low, ci.high


def matched_difference(table, column="post", bins=10):
    """Night users against others with a similar number of pre-launch orders.

    Customers are cut into pre-launch activity bins. The gap is measured inside each bin and then
    averaged, weighted by the number of night users in the bin.
    """
    strata = pd.qcut(table.pre_orders.rank(method="first"), bins, labels=False)
    gaps, variances, weights = [], [], []
    for _, t in table.groupby(strata):
        a, b = t.loc[t.group == USER, column], t.loc[t.group == OTHER, column]
        if len(a) > 1 and len(b) > 1:
            gaps.append(a.mean() - b.mean())
            variances.append(a.var() / len(a) + b.var() / len(b))
            weights.append(len(a))
    w = np.array(weights) / np.sum(weights)
    gap, se = float(w @ gaps), float(np.sqrt(w ** 2 @ variances))
    return gap, gap - 1.96 * se, gap + 1.96 * se


def comparison(table):
    a, b = table[table.group == USER], table[table.group == OTHER]
    rows = [("1. Simple gap in weekly day orders since launch", *_difference(a.post, b.post)),
            ("2. Same gap before night delivery existed", *_difference(a.pre, b.pre)),
            ("3. Difference in the change (difference-in-differences)", *_difference(a.change, b.change)),
            ("4. Gap between customers with similar pre-launch activity", *matched_difference(table))]
    return pd.DataFrame(rows, columns=["estimate", "day_orders_per_week", "ci_low", "ci_high"])


def group_summary(table):
    out = table.groupby("group")[["pre", "post", "change"]].mean()
    out.insert(0, "customers", table.group.value_counts())
    return out.loc[[USER, OTHER]].reset_index()


def build(orders):
    table = customer_days(orders)
    return {"daytime_groups": group_summary(table), "daytime_estimates": comparison(table)}
