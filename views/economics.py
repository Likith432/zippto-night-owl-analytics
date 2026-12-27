import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from metrics import breakdown, gap_steps, kpis, rupees
from ui import views, GAIN, LOSS, NIGHT, chart, page_header, section, selection, show, table

page_header("Unit economics", "Where does the money go, from GMV to contribution?")
d = selection()
night, day = kpis(d[d.is_night]), kpis(d[~d.is_night])

view = views("economics", ['Night vs day', 'Hour and city', 'What would fix it'])

if view == "Night vs day":
    lines = [("GMV", "gmv", 1), ("Discount", "discount", -1), ("Delivery fees", "delivery_fee", 1),
             ("Net revenue", "net_revenue", 1), ("Rider cost", "rider_cost", -1),
             ("Packaging", "packaging_cost", -1), ("Night store cost", "store_cost", -1),
             ("Contribution", "contribution", 1)]
    rows = {"Line": ["Orders", *[name for name, _, _ in lines]]}
    for label, k in (("Night", night), ("Day", day)):
        if k:
            rows[f"{label} total"] = [f"{k['orders']:,}", *[rupees(s * k[c]) for _, c, s in lines]]
            rows[f"{label} per order"] = ["", *[rupees(s * k[c] / k["orders"]) for _, c, s in lines]]
    st.dataframe(rows, hide_index=True, width="stretch")
    st.caption("Net revenue = 22% × (GMV − discount) + delivery fee. Costs are shown as negatives.")
    if night and day:
        steps = gap_steps(night, day)
        figure = go.Figure(go.Waterfall(
            x=["Day order", *steps.line, "Night order"],
            y=[day["cm_per_order"], *steps.change, 0],
            measure=["absolute", *["relative"] * len(steps), "total"],
            text=[rupees(v) for v in [day["cm_per_order"], *steps.change, night["cm_per_order"]]],
            textposition="outside", cliponaxis=False,
            decreasing={"marker": {"color": LOSS}}, increasing={"marker": {"color": GAIN}},
            totals={"marker": {"color": NIGHT}}))
        figure.update_layout(title="Why a night order earns less than a day order (₹ per order)")
        chart(figure, 420)
    else:
        st.info("Include both night and day hours to compare them.")

elif view == "Hour and city":
    hourly = breakdown(d, "order_hour")
    figure = px.bar(hourly, x="order_hour", y="cm_per_order", title="Contribution per order by IST hour (₹)",
                    labels={"order_hour": "Hour of day", "cm_per_order": "₹ per order"})
    figure.update_traces(marker_color=[LOSS if v < 0 else GAIN for v in hourly.cm_per_order])
    chart(figure)
    grid = breakdown(d, ["city", "hour_band"]).pivot(index="city", columns="hour_band", values="cm_per_order")
    order = [b for b in ["Night (00-04)", "Morning (06-12)", "Afternoon (12-17)", "Evening (17-24)"] if b in grid]
    figure = px.imshow(grid[order], text_auto=".1f", color_continuous_scale="RdYlGn", color_continuous_midpoint=0,
                       title="Contribution per order: city by hour band (₹)", aspect="auto",
                       labels={"x": "", "y": "", "color": "₹"})
    chart(figure)
    st.caption("The cost sheet gives a store cost for night only, so day and night margins are not like for like.")

elif view == "What would fix it":
    st.caption("All cities, all 8 weeks since launch. Sidebar filters do not apply to this tab.")
    section("Fee policy")
    policy = table("fee_scenarios")
    figure = px.bar(policy, x="policy", y="night_contribution_rs", title="Night contribution over 8 weeks (₹)",
                    labels={"policy": "", "night_contribution_rs": "₹"}, text_auto=",.0f")
    figure.update_traces(marker_color=[LOSS if v < 0 else GAIN for v in policy.night_contribution_rs])
    chart(figure)
    st.caption("Scales each randomised group's behaviour to all assigned customers. Store cost stays fixed.")
    section("Break-even levers", "How far one lever alone must move")
    show(table("breakeven"), {"lever": "Lever", "today": "Today", "needed_to_break_even": "Needed"},
         number=["Today", "Needed"])
    with st.expander("What-if scenarios (night contribution over 8 weeks)"):
        show(table("scenarios"), {"scenario": "Scenario", "night_contribution_8_weeks": "Night contribution"},
             money=["Night contribution"], signed=["Night contribution"])
        st.caption("Arithmetic what-ifs, not forecasts: they ignore how customers would react.")
    with st.expander("How sure are we? (95% intervals from resampling whole nights)"):
        show(table("uncertainty"), {"city": "City", "night_cm_per_order": "Night contribution / order",
                                    "ci_low": "95% low", "ci_high": "95% high",
                                    "pct_of_resamples_loss_making": "Resamples losing money"},
             money=["Night contribution / order", "95% low", "95% high"], percent=["Resamples losing money"],
             signed=["Night contribution / order"])
