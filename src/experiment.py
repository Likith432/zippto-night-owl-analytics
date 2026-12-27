"""Free delivery versus control (M4). The customer was randomised, so the customer is the unit."""
import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

FREE, CONTROL, SEED = "free_delivery", "control", 42


def arms(table, column):
    """(free values, control values) of one column."""
    return (table.loc[table.experiment_group == FREE, column].to_numpy(float),
            table.loc[table.experiment_group == CONTROL, column].to_numpy(float))


def compare(free, control):
    """Difference in means with a Welch 95% interval and p-value."""
    res = stats.ttest_ind(free, control, equal_var=False)
    ci = res.confidence_interval()
    return {"control": control.mean(), "free_delivery": free.mean(), "difference": free.mean() - control.mean(),
            "ci_low": ci.low, "ci_high": ci.high, "p_value": res.pvalue}


def proportions(free, control):
    """Two-proportion z-test and 95% interval."""
    p1, p0, n1, n0 = free.mean(), control.mean(), len(free), len(control)
    pooled = (free.sum() + control.sum()) / (n1 + n0)
    z = (p1 - p0) / np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n0))
    half = 1.96 * np.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    return {"control": p0, "free_delivery": p1, "difference": p1 - p0,
            "ci_low": p1 - p0 - half, "ci_high": p1 - p0 + half, "p_value": 2 * stats.norm.sf(abs(z))}


def aov(table, draws=2000):
    """Night AOV. Orders from one customer are linked, so whole customers are resampled."""
    rng, samples, point = np.random.default_rng(SEED), [], []
    for group in (FREE, CONTROL):
        t = table[(table.experiment_group == group) & (table.night_orders > 0)]
        gmv, n = t.night_gmv.to_numpy(), t.night_orders.to_numpy()
        picks = rng.integers(0, len(t), (draws, len(t)))
        samples.append(gmv[picks].sum(axis=1) / n[picks].sum(axis=1))
        point.append(gmv.sum() / n.sum())
    diff = samples[0] - samples[1]
    low, high = np.percentile(diff, [2.5, 97.5])
    p = min(1.0, 2 * min((diff <= 0).mean(), (diff >= 0).mean()))
    return {"control": point[1], "free_delivery": point[0], "difference": point[0] - point[1],
            "ci_low": low, "ci_high": high, "p_value": p}


def holm(p_values):
    """Holm correction for testing several metrics at once."""
    p = np.asarray(p_values, float)
    order = np.argsort(p)
    adjusted = np.minimum(1, np.maximum.accumulate(p[order] * (len(p) - np.arange(len(p)))))
    out = np.empty(len(p))
    out[order] = adjusted
    return out


def effects(table):
    """The four metrics the brief asks for, plus guardrails."""
    rows = [("Night conversion", "primary", proportions(*arms(table, "converted"))),
            ("Night orders per user", "primary", compare(*arms(table, "night_orders"))),
            ("Night AOV (Rs)", "primary", aov(table)),
            ("Night contribution per user (Rs)", "primary", compare(*arms(table, "night_contribution"))),
            ("Day orders per user", "guardrail", compare(*arms(table, "day_orders"))),
            ("All-hours contribution per user (Rs)", "guardrail", compare(*arms(table, "all_contribution")))]
    out = pd.DataFrame([{"metric": name, "role": role, **result} for name, role, result in rows])
    out["lift_pct"] = 100 * out.difference / out.control
    primary = out.role == "primary"
    out.loc[primary, "p_holm"] = holm(out.loc[primary, "p_value"])
    return out


def balance(table):
    """Were the groups alike before launch? SMD below 0.1 counts as balanced."""
    counts = table.experiment_group.value_counts()
    rows = [("Sample ratio 50/50", None, stats.chisquare(counts).pvalue)]
    for column in ("pre_orders", "pre_gmv"):
        free, control = arms(table, column)
        smd = (free.mean() - control.mean()) / np.sqrt((free.var(ddof=1) + control.var(ddof=1)) / 2)
        rows.append((column, smd, stats.ttest_ind(free, control, equal_var=False).pvalue))
    for column in ("city", "signup_month"):
        cross = pd.crosstab(table[column], table.experiment_group)
        rows.append((column + " mix", None, stats.chi2_contingency(cross).pvalue))
    return pd.DataFrame(rows, columns=["measure", "smd", "p_value"])


def cuped(table):
    """Use pre-launch orders to remove noise that has nothing to do with the treatment."""
    x, y = table.pre_orders.to_numpy(float), table.night_orders.to_numpy(float)
    theta = np.cov(x, y)[0, 1] / x.var(ddof=1)
    adjusted = table.assign(adjusted=y - theta * (x - x.mean()))
    rows = [("Unadjusted", compare(*arms(table, "night_orders"))),
            ("CUPED adjusted", compare(*arms(adjusted, "adjusted")))]
    return pd.DataFrame([{"estimate": name, **r} for name, r in rows])


def weekly_panel(table, weekly):
    """Customer x week night orders, with zeros for weeks without an order."""
    wide = weekly.pivot(index="customer_id", columns="week", values="orders")
    wide = wide.reindex(index=table.customer_id, columns=range(1, 9)).fillna(0)
    wide["experiment_group"] = table.experiment_group.to_numpy()
    return wide


def novelty(panel):
    """Lift week by week, then early weeks against late weeks."""
    rows = []
    for week in range(1, 9):
        r = compare(*arms(panel, week))
        scale = 100 / r["control"]
        rows.append({"week": week, "lift_pct": r["difference"] * scale,
                     "ci_low_pct": r["ci_low"] * scale, "ci_high_pct": r["ci_high"] * scale})
    early, late = panel[[1, 2]].mean(axis=1), panel[[5, 6, 7, 8]].mean(axis=1)
    both = panel.assign(early=early, late=late, change=late - early)
    periods = pd.DataFrame([{"period": name, **compare(*arms(both, column))}
                            for name, column in [("weeks 1-2", "early"), ("weeks 5-8", "late"),
                                                 ("late minus early", "change")]])
    return pd.DataFrame(rows), periods


def by_city(table):
    """Exploratory. The last column tests whether cities differ more than chance would give."""
    rows = [{"city": city, **compare(*arms(t, "night_orders"))} for city, t in table.groupby("city")]
    out = pd.DataFrame(rows)
    weight = 1 / ((out.ci_high - out.ci_low) / 3.92) ** 2
    pooled = (weight * out.difference).sum() / weight.sum()
    q = (weight * (out.difference - pooled) ** 2).sum()
    out["p_cities_differ"] = stats.chi2.sf(q, len(out) - 1)
    return out


def economics(table, panel, fee):
    """What the waived fee bought, over all eight weeks and over weeks 5 to 8."""
    n_free = (table.experiment_group == FREE).sum()
    rows = []
    for name, weeks in [("Weeks 1-8", range(1, 9)), ("Weeks 5-8", range(5, 9))]:
        free, control = arms(panel.assign(total=panel[list(weeks)].sum(axis=1)), "total")
        extra = (free.mean() - control.mean()) * n_free
        waived = free.sum() * fee
        rows.append({"period": name, "free_group_night_orders": free.sum(), "extra_orders": extra,
                     "fees_waived_rs": waived,
                     "waived_fee_per_extra_order_rs": waived / extra if extra > 0 else np.nan})
    return pd.DataFrame(rows)


def figure(weekly, path):
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.errorbar(weekly.week, weekly.lift_pct, marker="o", capsize=4,
                yerr=[weekly.lift_pct - weekly.ci_low_pct, weekly.ci_high_pct - weekly.lift_pct])
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Free delivery: lift in night orders per user, by week (95% interval)")
    ax.set_xlabel("Week since launch")
    ax.set_ylabel("Lift (%)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
