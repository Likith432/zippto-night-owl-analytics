import plotly.express as px
import streamlit as st

from metrics import breakdown, kpis, rupees
from ui import GAIN, LOSS, PERIOD_COLOURS, cards, chart, page_header, selection, show, tone, views, with_period

page_header("Key figures", "Performance for the period and filters chosen in the sidebar.")
d = selection()
k = kpis(d)
n, day = kpis(d[d.is_night]), kpis(d[~d.is_night])
cards([
    ("Delivered orders", f"{k['orders']:,}", "Non-test, de-duplicated"),
    ("GMV", rupees(k["gmv"], True), "Before discounts and refunds"),
    ("Average order value", rupees(k["aov"]), "GMV ÷ orders"),
    ("Contribution per order", rupees(k["cm_per_order"]), "After rider, packaging, store cost",
     tone(k["cm_per_order"])),
])
cards([
    ("Night share of orders", f"{k['night_share']:.2f}%", "Orders placed 00:00–04:00"),
    ("Night repeat rate", f"{n['repeat_rate']:.2f}%" if n else "–", "Night customers with 2+ night orders"),
    ("On-time delivery", f"{k['on_time']:.2f}%", "Promise: night 15 min, day 10 min"),
    ("Refund rate", f"{k['refund_rate']:.2f}%", "Refunded GMV as % of GMV"),
], small=True)

view = views("performance", ["Weekly trend", "Night vs day", "Cities"])
if view == "Night vs day":
    lines = [("Orders", lambda x: f"{x['orders']:,}"), ("GMV", lambda x: rupees(x["gmv"], True)),
             ("Average order value", lambda x: rupees(x["aov"])),
             ("Contribution per order", lambda x: rupees(x["cm_per_order"])),
             ("Total contribution", lambda x: rupees(x["contribution"], True)),
             ("Repeat rate (within that period)", lambda x: f"{x['repeat_rate']:.2f}%"),
             ("On time", lambda x: f"{x['on_time']:.2f}%"), ("Refund rate", lambda x: f"{x['refund_rate']:.2f}%")]
    st.dataframe({"Measure": [name for name, _ in lines],
                  "🌙 Night": [f(n) if n else "–" for _, f in lines],
                  "☀️ Day": [f(day) if day else "–" for _, f in lines]}, hide_index=True, width="stretch")
elif view == "Weekly trend":
    weekly = breakdown(with_period(d), ["week_start", "period"])
    figure = px.line(weekly, x="week_start", y="cm_per_order", color="period", markers=True,
                     color_discrete_map=PERIOD_COLOURS, title="Contribution per order by week",
                     labels={"week_start": "", "cm_per_order": "₹ per order", "period": ""})
    figure.add_hline(y=0, line_width=1, line_dash="dot")
    chart(figure, dates=True)
else:
    if n:
        by_city = breakdown(d[d.is_night], "city").sort_values("cm_per_order")
        figure = px.bar(by_city, x="city", y="cm_per_order", title="Night contribution per order by city",
                        labels={"city": "", "cm_per_order": "₹ per order"}, text_auto=".1f")
        figure.update_traces(marker_color=[LOSS if v < 0 else GAIN for v in by_city.cm_per_order])
        figure.add_hline(y=0, line_width=1)
        chart(figure)
    st.caption("Ranked by net GMV (GMV minus refunds).")
    ranked = breakdown(d, "city").sort_values("net_gmv", ascending=False)
    ranked.insert(0, "rank", range(1, len(ranked) + 1))
    show(ranked[["rank", "city", "orders", "net_gmv", "aov", "cm_per_order"]],
         {"rank": "Rank", "city": "City", "orders": "Orders", "net_gmv": "Net GMV", "aov": "AOV",
          "cm_per_order": "Contribution / order"},
         money=["Net GMV", "AOV", "Contribution / order"], count=["Orders"], signed=["Contribution / order"])
