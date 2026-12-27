"""Bonus 3: "Ask the data". Rule-based, not a language model.

It maps a question to one of the dashboard's own metric functions, so an answer can never differ
from the dashboard. Every word must be understood; otherwise it refuses, because silently ignoring
a word ("in Pune", "on Friday") would give a confident wrong answer.
"""
import re
from dataclasses import dataclass

import pandas as pd

import config as cfg
from metrics import breakdown, kpis, rupees

# key: (phrases, label, column in breakdown(), formatter)
METRICS = {
    "cm_per_order": (["contribution margin per order", "contribution per order", "margin per order",
                      "contribution margin", "profit per order", "contribution", "margin", "profit",
                      "profitability", "profitable"],
                     "contribution per order", rupees),
    "aov": (["average order value", "aov", "basket size", "basket value"], "average order value", rupees),
    "on_time": (["on time", "on-time", "punctuality"], "on-time delivery", lambda v: f"{v:.2f}%"),
    "refund_rate": (["refund rate", "refunds"], "refund rate (% of GMV)", lambda v: f"{v:.2f}%"),
    "net_gmv": (["net gmv"], "net GMV", rupees),
    "gmv": (["gmv", "sales"], "GMV", rupees),
    "repeat_rate": (["repeat rate", "repeat"], "repeat rate (2 or more orders)", lambda v: f"{v:.2f}%"),
    "night_share": (["night share", "share of night orders", "share of orders"],
                    "night share of orders", lambda v: f"{v:.2f}%"),
    "orders": (["how many orders", "number of orders", "order count", "orders"], "delivered orders",
               lambda v: f"{v:,.0f}"),
}
FILLER = set("what is was the a an of for in at on by and or vs versus compare compared between do does we "
             "are our city cities which show me tell give how much many night nightly day daytime time "
             "since launch before has have had worst best highest lowest most least per order delivery "
             "delivered rate to with".split())
EXAMPLES = ["What is the contribution per order at night?", "Which city has the worst night margin?",
            "AOV in Bangalore night vs day", "On-time rate by city at night",
            "What is the night repeat rate?", "How many orders before launch?"]


@dataclass
class Answer:
    ok: bool
    text: str
    table: pd.DataFrame = None
    how: str = ""


def refuse(reason):
    return Answer(False, f"I can't answer that safely: {reason}. Try one of the example questions.")


def _take(text, phrase):
    pattern = rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])"
    return re.sub(pattern, " ", text), bool(re.search(pattern, text))


def parse(question):
    """Returns (spec, None) or (None, reason)."""
    text = " " + re.sub(r"[^a-z0-9\- ]", " ", question.lower()) + " "
    if re.search(r"\b(per|by|a|each|every) (day|night)\b(?! order)", text):
        return None, "I don't give daily averages or day-by-day breakdowns"
    before = "before launch" in text
    night = bool(re.search(r"\bnight(ly)?\b", text))
    day = bool(re.search(r"\b(day|daytime)\b", text))
    found = []
    phrases = sorted(((p, key) for key, (ps, *_) in METRICS.items() for p in ps), key=lambda x: -len(x[0]))
    for phrase, key in phrases:
        text, hit = _take(text, phrase)
        if hit and key not in found:
            found.append(key)
    if len(found) > 1 and "orders" in found:
        found.remove("orders")
    cities = []
    for alias, city in cfg.CITY_MAP.items():
        text, hit = _take(text, alias)
        if hit and city not in cities:
            cities.append(city)
    unknown = [w for w in text.split() if w not in FILLER]
    if unknown:
        return None, f"I don't understand '{' '.join(unknown)}'"
    if len(found) != 1:
        return None, "ask about exactly one metric"
    words = set(question.lower().replace("?", "").split())
    by_city = bool(words & {"city", "cities"})
    rank = next((w for w in ("worst", "best", "highest", "lowest", "most", "least") if w in words), None)
    if rank and not by_city:
        return None, "I can only rank cities"
    if before and night:
        return None, "there were no night orders before launch"
    return {"metric": found[0], "cities": cities, "before": before, "by_city": by_city, "rank": rank,
            "period": "night" if night and not day else "day" if day and not night else
                      "both" if night and day else "all"}, None


def answer(question, orders):
    spec, reason = parse(question)
    if spec is None:
        return refuse(reason)
    metric, period = spec["metric"], spec["period"]
    _, label, shown = METRICS[metric]
    d = orders[orders.is_post_launch != spec["before"]]
    if spec["cities"]:
        d = d[d.city.isin(spec["cities"])]
    # Money and margin mean little when night and day are blended, so they are always split
    if period == "all" and metric in ("cm_per_order", "aov", "on_time", "refund_rate") and not spec["before"]:
        period = "both"
    if metric == "night_share":
        period = "all"
    if period in ("night", "day"):
        d = d[d.is_night == (period == "night")]
    if d.empty:
        return refuse("no orders match")

    groups = (["city"] if spec["by_city"] or len(spec["cities"]) > 1 else []) + (["is_night"] if period == "both" else [])
    scope = "before launch" if spec["before"] else "since launch (28 Sep 2026)"
    how = f"Delivered orders {scope}; period: {period}; cities: {', '.join(spec['cities']) or 'all'}"
    if not groups:
        where = f" for {period} orders" if period != "all" else ""
        return Answer(True, f"The {label}{where} {scope} is {shown(kpis(d)[metric])}.", how=how)

    if metric in ("repeat_rate", "night_share"):
        rows = [{**dict(zip(groups, k)), metric: kpis(t)[metric]} for k, t in d.groupby(groups, observed=True)]
        out = pd.DataFrame(rows)
    else:
        out = breakdown(d, groups)[groups + [metric]]
    if "is_night" in out:
        out = out.assign(is_night=out.is_night.map({True: "Night", False: "Day"})).rename(columns={"is_night": "period"})
    # "highest" and "lowest" are literal; "best" and "worst" depend on whether more is good
    rank = spec["rank"]
    low_is_good = metric == "refund_rate"
    ascending = rank in ("lowest", "least") or (rank == "worst" and not low_is_good) or (rank == "best" and low_is_good)
    out = out.sort_values(metric, ascending=ascending)
    text = f"{label[0].upper() + label[1:]} {scope}:"
    if spec["rank"]:
        if period == "both":
            return refuse("say night or day when ranking cities")
        top = out.iloc[0]
        text = f"{top.city} has the {spec['rank']} {label} {scope}: {shown(top[metric])}."
    out = out.assign(**{metric: out[metric].map(shown)}).rename(columns={metric: label})
    return Answer(True, text, out, how)
