"""Unit economics (M2): break-even points, the day-night gap, scenarios, uncertainty and charts."""
import matplotlib
import numpy as np
import pandas as pd
import config as cfg
from answers import markdown, rupees

SEED = 42
PER_ORDER = {"goods_margin": 1, "delivery_fees": 1, "rider_cost": -1, "packaging_cost": -1, "store_cost": -1}


def day_night_gap(statement):
    """Which lines explain why a night order earns less than a day order?"""
    per = statement.set_index("period")[list(PER_ORDER)].div(statement.set_index("period").orders, axis=0)
    signed = per * pd.Series(PER_ORDER)
    gap = signed.loc["night"] - signed.loc["day"]
    out = pd.DataFrame({"line": gap.index, "day_per_order": per.loc["day"].round(2).values,
                        "night_per_order": per.loc["night"].round(2).values,
                        "effect_on_night_vs_day": gap.round(2).values})
    return out


def breakeven(night, costs):
    """How far each lever would have to move, on its own, for night to break even."""
    n, loss = night.orders, -night.contribution
    before_store = (night.contribution + night.store_cost) / n
    store_nights = night.store_cost / costs["night_store_cost_per_store_per_night_inr"]
    rows = [
        ("Night orders per store-night", n / store_nights, night.store_cost / before_store / store_nights),
        ("Rider cost per night order (Rs)", night.rider_cost / n, (night.rider_cost - loss) / n),
        ("Delivery fee per night order (Rs)", night.delivery_fees / n, (night.delivery_fees + loss) / n),
        ("Gross margin on goods (%)", 100 * costs["gross_margin_on_goods"],
         100 * (night.goods_margin + loss) / night.net_merchandise),
        ("Average order value, GMV (Rs)", night.gmv / n,
         night.gmv / n + loss / n / (costs["gross_margin_on_goods"])),
        ("Store cost per store-night (Rs)", costs["night_store_cost_per_store_per_night_inr"],
         (night.store_cost - loss) / store_nights),
    ]
    out = pd.DataFrame(rows, columns=["lever", "today", "needed_to_break_even"])
    return out.round(2)


def scenarios(night, stores, free_orders, fee):
    """Arithmetic what-ifs. Every order not mentioned is assumed to stay the same."""
    losing_cities = stores.groupby("city").total_contribution.sum().nsmallest(2)
    losing_stores = stores[stores.total_contribution < 0]
    rows = [
        ("Actual", night.contribution),
        (f"Free-delivery group also pays Rs {fee:.0f} (no orders lost, so an upper bound)",
         night.contribution + free_orders * fee),
        (f"No night delivery in {' and '.join(losing_cities.index)} (those orders lost)",
         night.contribution - losing_cities.sum()),
        (f"Close the {len(losing_stores)} loss-making night stores (those orders lost)",
         night.contribution - losing_stores.total_contribution.sum()),
    ]
    return pd.DataFrame(rows, columns=["scenario", "night_contribution_8_weeks"]).round(0)


def uncertainty(con, draws=2000):
    """95% interval for night contribution per order, resampling whole nights."""
    return resample_nights(con.execute("""SELECT order_date, city, count(*) AS n, sum(contribution) AS total
                       FROM order_contribution WHERE is_night GROUP BY ALL ORDER BY 1, 2""").df(), draws)


def resample_nights(d, draws=2000):
    """d has one row per night and city: order_date, city, n (orders), total (contribution)."""
    n = d.pivot(index="order_date", columns="city", values="n")
    total = d.pivot(index="order_date", columns="city", values="total")
    picks = np.random.default_rng(SEED).integers(0, len(n), (draws, len(n)))
    rows = []
    for name, cols in [("All cities", list(n.columns))] + [(c, [c]) for c in n.columns]:
        t, k = total[cols].sum(axis=1).values, n[cols].sum(axis=1).values
        sample = t[picks].sum(axis=1) / k[picks].sum(axis=1)
        low, high = np.percentile(sample, [2.5, 97.5])
        rows.append((name, round(t.sum() / k.sum(), 2), round(low, 2), round(high, 2),
                     round(100 * (sample < 0).mean(), 1)))
    return pd.DataFrame(rows, columns=["city", "night_cm_per_order", "ci_low", "ci_high",
                                       "pct_of_resamples_loss_making"])


def reconcile(statement, cells, stores, q06, total_store_cost):
    """The same money, added up different ways, must agree."""
    s = statement.set_index("period")
    night = s.loc["night"]
    steps = (s.goods_margin + s.delivery_fees - s.rider_cost - s.packaging_cost - s.store_cost)
    q = q06.set_index("period")
    close = lambda a, b, tol=1.0: bool(np.all(np.abs(np.asarray(a, float) - np.asarray(b, float)) <= tol))
    results = {
        "statement lines add up to contribution": close(steps, s.contribution),
        "per order figures equal question 6": close(s.contribution / s.orders, q.cm_per_order.reindex(s.index), 0.006),
        "every store-night cost is allocated": close(night.store_cost, total_store_cost),
        "hour band x city cells add up to the total": close(cells.total_contribution.sum(),
                                                            s.contribution.sum(), len(cells)),
        "stores add up to the night total": close(stores.total_contribution.sum(), night.contribution, len(stores)),
    }
    return pd.DataFrame({"check": results.keys(), "result": ["PASS" if v else "FAIL" for v in results.values()]})


def figures(gap, statement, hourly, folder):
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    folder.mkdir(parents=True, exist_ok=True)
    s = statement.set_index("period")

    # Waterfall from day contribution per order to night contribution per order
    start, end = (s.contribution / s.orders)[["day", "night"]]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar("Day", start, color="#4c78a8")
    running = start
    for row in gap.itertuples():
        change = row.effect_on_night_vs_day
        ax.bar(row.line.replace("_", "\n"), change, bottom=running, color="#54a24b" if change > 0 else "#e45756")
        running += change
    ax.bar("Night", end, color="#4c78a8")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylim(top=start * 1.18)
    labels = [start, *gap.effect_on_night_vs_day, end]
    tops = [start, *(start + gap.effect_on_night_vs_day.cumsum() - gap.effect_on_night_vs_day.clip(upper=0)), 0]
    for x, (value, top) in enumerate(zip(labels, tops)):
        ax.text(x, top + 2, f"{value:.0f}", ha="center")
    ax.set_title("Contribution per order: day to night (Rs)")
    fig.tight_layout()
    fig.savefig(folder / "day_to_night_waterfall.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(hourly.order_hour, hourly.cm_per_order,
           color=np.where(hourly.cm_per_order < 0, "#e45756", "#4c78a8"))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Contribution per order by IST hour (Rs), since launch")
    ax.set_xlabel("Hour of day")
    fig.tight_layout()
    fig.savefig(folder / "margin_by_hour.png", dpi=150)
    plt.close(fig)


def write_report(t):
    s = t["statement"].set_index("period")
    per = s.contribution / s.orders
    before = (s.contribution + s.store_cost) / s.orders
    stores = t["by_store"]
    weeks = t["by_week"][t["by_week"].period == "night"]
    city = t["uncertainty"]
    cells = t["by_hour_band_city"].pivot(index="city", columns="hour_band", values="cm_per_order").reset_index()
    text = [
        "# Unit economics (M2)",
        "Since 28 September 2026, delivered orders. Contribution = 22% x (GMV - discount) + delivery fee "
        "- rider - packaging - night store cost.",
        "## Are night orders margin-positive?",
        f"**No.** A night order contributes {rupees(per['night'])} and a day order {rupees(per['day'])}. "
        f"Before the store cost a night order earns {rupees(before['night'])}, so night covers its variable "
        "costs but not the cost of keeping stores open. "
        f"{int((stores.total_contribution > 0).sum())} of {len(stores)} night stores made money. "
        f"Weekly night margin per order moved from {rupees(weeks.cm_per_order.iloc[0])} in the first week to "
        f"{rupees(weeks.cm_per_order.iloc[-1])} in the last.",
        "## Contribution per order by hour band and city (Rs)", markdown(cells.round(2)),
        "Store cost is charged to the night band only; the cost sheet gives no day store cost, so day and "
        "night margins are not like for like.",
        "## Why a night order earns less than a day order", markdown(t["day_night_gap"]),
        "![Day to night](figures/day_to_night_waterfall.png)", "![By hour](figures/margin_by_hour.png)",
        "## What it would take to break even", "Each lever on its own, everything else unchanged.",
        markdown(t["breakeven"]),
        "## Scenarios", markdown(t["scenarios"]),
        "## How sure are we?", markdown(city),
        "## Night stores", markdown(stores),
        "## Limits",
        "- Eight weeks of data with no holiday season.\n- Refunds are not deducted here; see the sensitivity "
        "in answers.md.\n- Scenarios are arithmetic, not forecasts: they ignore how customers would react "
        "and any day orders lost when a store stops night delivery.",
    ]
    (cfg.REPORTS / "unit_economics.md").write_text("\n\n".join(text) + "\n", encoding="utf-8")
