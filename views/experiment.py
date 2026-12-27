import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from metrics import breakdown, rupees
from ui import (views, DAY, GAIN, GROUP_NAMES, LOSS, NIGHT, callout, cards, chart, page_header, section, selection, show,
                table, tone, with_period)

page_header("Free delivery test", "Did waiving the night delivery fee pay for itself?")
effects = table("effects")
e = effects.set_index("metric")
orders, margin = e.loc["Night orders per user"], e.loc["Night contribution per user (Rs)"]
conversion, aov = e.loc["Night conversion"], e.loc["Night AOV (Rs)"]
summary = table("experiment_summary").iloc[0]

if margin.ci_high < 0:
    callout("No. It bought more orders but lost contribution per user.", "Do not roll it out in this form.", LOSS)
else:
    callout("The effect on contribution is not clearly negative.", "Read the intervals below.")
st.caption(f"Randomised result: {int(summary.assigned):,} assigned customers over 8 weeks. "
           "Sidebar filters do not apply until the last table.")

cards([
    ("Night orders per user", f"{orders.lift_pct:+.2f}%",
     f"{orders.control:.4f} control → {orders.free_delivery:.4f} free", tone(orders.lift_pct)),
    ("Night contribution per user", rupees(margin.difference),
     f"95% interval {rupees(margin.ci_low)} to {rupees(margin.ci_high)}", tone(margin.difference)),
    ("Night conversion", f"{100 * conversion.difference:+.2f} pts", f"p = {conversion.p_value:.2f}, not significant",
     "#8a8fa8"),
    ("Night average order value", rupees(aov.difference), f"p = {aov.p_value:.2f}, not significant", "#8a8fa8"),
])

view = views("experiment", ['Results', 'Novelty over time', 'Money', 'Could it be wrong?'])

if view == "Results":
    show(effects[["metric", "role", "control", "free_delivery", "difference", "ci_low", "ci_high",
                  "p_value", "p_holm", "lift_pct"]],
         {"metric": "Metric", "role": "Role", "control": "Control", "free_delivery": "Free delivery",
          "difference": "Difference", "ci_low": "95% low", "ci_high": "95% high", "p_value": "p",
          "p_holm": "p (Holm)", "lift_pct": "Lift"},
         precise=["Control", "Free delivery", "Difference", "95% low", "95% high", "p", "p (Holm)"],
         percent=["Lift"])
    st.caption("Conversion is a share: 0.2118 means 21.18% of assigned customers ordered at night. "
               "Holm adjusts for testing four primary metrics.")

elif view == "Novelty over time":
    weekly = table("weekly_lift")
    figure = px.scatter(weekly, x="week", y="lift_pct", error_y=weekly.ci_high_pct - weekly.lift_pct,
                        error_y_minus=weekly.lift_pct - weekly.ci_low_pct,
                        title="Lift in night orders per user by week (%, 95% interval)",
                        labels={"week": "Week since launch", "lift_pct": "Lift (%)"})
    figure.update_traces(mode="lines+markers", marker_color=NIGHT)
    figure.add_hline(y=0, line_width=1)
    chart(figure)
    per_week = table("weekly_orders")
    figure = go.Figure()
    for column, colour in (("control", DAY), ("free_delivery", NIGHT)):
        figure.add_scatter(x=per_week.week, y=per_week[column], name=GROUP_NAMES[column],
                           mode="lines+markers", line=dict(color=colour))
    figure.update_layout(title="Night orders per assigned user by week", xaxis_title="Week since launch")
    chart(figure.update_yaxes(rangemode="tozero"))
    st.markdown("The lift is large at first and fades: a **novelty effect**. "
                "Do not project the 8-week average into the future.")

elif view == "Money":
    money = table("incremental")
    figure = go.Figure(go.Bar(
        x=money.period, y=money.incremental_rs,
        marker_color=[LOSS if v < 0 else GAIN for v in money.incremental_rs],
        error_y=dict(type="data", array=money.ci_high_rs - money.incremental_rs,
                     arrayminus=money.incremental_rs - money.ci_low_rs),
        text=[rupees(v, True) for v in money.incremental_rs]))
    figure.update_layout(title="Incremental contribution from free delivery, before store cost (₹, 95% interval)")
    chart(figure)
    day_p = money.set_index("period").p_value["Day"]
    st.caption(f"The day-time gain is not statistically clear (p = {day_p:.2f}); the night loss is.")
    cards([("Order lift observed", f"{summary.observed_lift_pct:.1f}%", "Night orders per assigned user"),
           ("Order lift needed to break even", f"{summary.breakeven_lift_pct:.1f}%",
            f"Free order earns {rupees(summary.margin_per_order_free)} before store cost, paid order "
            f"{rupees(summary.margin_per_order_control)}", LOSS)])
    show(table("fee_fit")[["period", "extra_orders", "fees_waived_rs", "waived_fee_per_extra_order_rs"]],
         {"period": "Period", "extra_orders": "Extra orders", "fees_waived_rs": "Fees waived (₹)",
          "waived_fee_per_extra_order_rs": "Waived per extra order (₹)"},
         money=["Fees waived (₹)", "Waived per extra order (₹)"], count=["Extra orders"])

elif view == "Could it be wrong?":
    st.markdown("**Were the groups alike before launch?** A standardised difference (smd) below 0.1 and a "
                "p-value above 0.05 mean no sign of imbalance.")
    show(table("balance"), {"measure": "Check", "smd": "smd", "p_value": "p"}, precise=["smd", "p"])
    st.markdown("**Does the effect differ by city?** Exploratory only.")
    show(table("city_effects")[["city", "control", "free_delivery", "difference", "ci_low", "ci_high",
                                "p_cities_differ"]],
         {"city": "City", "control": "Control", "free_delivery": "Free delivery", "difference": "Difference",
          "ci_low": "95% low", "ci_high": "95% high", "p_cities_differ": "p: cities differ"},
         precise=["Control", "Free delivery", "Difference", "95% low", "95% high", "p: cities differ"])
    st.markdown("""
**Limits**
- **Spillover:** both groups share stores and riders, so the free group could change service for control.
- **Short window:** 8 weeks cannot show long-term retention.
- **Fee design:** only full waiver was tested, not a smaller fee or a basket threshold.
- **Store cost:** left out per user, because a fixed cost does not change with one customer's fee.
""")

with st.expander("Your filtered selection, by group (descriptive, per order)"):
    d = with_period(selection())
    view = breakdown(d, ["experiment_group", "period"])
    view["experiment_group"] = view.experiment_group.map(GROUP_NAMES)
    show(view[["experiment_group", "period", "orders", "aov", "cm_per_order"]],
         {"experiment_group": "Group", "period": "Period", "orders": "Orders", "aov": "AOV",
          "cm_per_order": "Contribution / order"},
         money=["AOV", "Contribution / order"], count=["Orders"], signed=["Contribution / order"])
    st.caption("Judge the test by the randomised per-customer figures above, not by this table.")
