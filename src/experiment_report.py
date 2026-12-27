"""Writes reports/experiment.md from the result tables."""
import config as cfg
from answers import markdown


def rounded(frame):
    out = frame.copy()
    for column in out.select_dtypes("float"):
        digits = (lambda v: f"{v:.2g}") if column.startswith("p_") else (lambda v: f"{v:,.4f}".rstrip("0").rstrip("."))
        out[column] = out[column].map(lambda v, f=digits: "" if v != v else f(v))
    return out


def verdict(t):
    e = t["effects"].set_index("metric")
    orders, margin, conv = (e.loc[m] for m in ("Night orders per user", "Night contribution per user (Rs)",
                                               "Night conversion"))
    periods = t["periods"].set_index("period")
    early, late = (periods.loc[p] for p in ("weeks 1-2", "weeks 5-8"))
    significant = lambda r: "a significant" if r.p_holm < 0.05 else "no significant"
    return (f"Free delivery changed night orders per user by {orders.lift_pct:+.1f}% "
            f"and night contribution per user by Rs {margin.difference:+.2f} "
            f"(95% interval {margin.ci_low:.2f} to {margin.ci_high:.2f}). There was {significant(conv)} change "
            f"in conversion, so the extra orders look to come from buyers ordering more often. "
            f"The lift was {100 * early.difference / early.control:.1f}% in weeks 1-2 and "
            f"{100 * late.difference / late.control:.1f}% in weeks 5-8.\n\n"
            + ("**Recommendation: do not roll out free delivery in this form.** It buys orders and loses money."
               if margin.ci_high < 0 else
               "**Recommendation: evidence on margin is not strong enough to decide.**"))


def write(t):
    text = [
        "# Free delivery experiment (M4)",
        "42,000 customers, randomised one by one, followed for 8 weeks from 28 September 2026. "
        "Metrics are per assigned customer. Contribution is before the fixed night store cost.",
        "## Verdict", verdict(t),
        "## Was the randomisation sound?", markdown(rounded(t["balance"])),
        "## Effects", markdown(rounded(t["effects"])),
        "p_holm corrects for testing four primary metrics. AOV is measured only on buyers, and who buys "
        "could itself be affected by the fee, so read it with care.",
        "## Does pre-launch behaviour change the estimate?", markdown(rounded(t["cuped"])),
        "## Novelty effect", "![Weekly lift](figures/weekly_lift.png)",
        markdown(rounded(t["weekly"])), markdown(rounded(t["periods"])),
        "## What the waived fee bought", markdown(rounded(t["economics"])),
        "## By city (exploratory)", markdown(rounded(t["city"])),
        "## How could this result be wrong?",
        "- **Short window.** The lift was still moving at week 8, so the long-run effect is unknown.\n"
        "- **Shared stores and riders.** Both groups use them, so extra orders in one group could slow "
        "delivery for the other.\n"
        "- **One season, four cities.** No festival or holiday period is covered.\n"
        "- **Habit is not tested.** The fee was never switched back on, so we cannot tell whether "
        "free-delivery users would keep ordering at night while paying.\n"
        "- **City results** split the sample and were not the planned test.",
    ]
    (cfg.REPORTS / "experiment.md").write_text("\n\n".join(text) + "\n", encoding="utf-8")
