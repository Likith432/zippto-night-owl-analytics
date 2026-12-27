import plotly.express as px
import streamlit as st

from ui import NIGHT, callout, chart, page_header, section, show, table

page_header("Night users by day", "Do night users order more during the day too?")

groups = table("daytime_groups")
estimates = table("daytime_estimates")
effect = table("effects").set_index("metric").loc["Day orders per user"]

callout("No clear difference. Night users do not order noticeably more in the daytime.",
        "Every estimate is within about 0.015 day orders per customer per week of zero. "
        f"The randomised fee test agrees: {effect.lift_pct:+.2f}% day orders (p = {effect.p_value:.2f}).", NIGHT)

section("Four ways of asking", "Day orders per customer per week, night users minus others. Bars are 95% ranges.")
figure = px.scatter(estimates, x="day_orders_per_week", y="estimate", error_x=estimates.ci_high - estimates.day_orders_per_week,
                    error_x_minus=estimates.day_orders_per_week - estimates.ci_low,
                    labels={"day_orders_per_week": "Difference", "estimate": ""}, title="Difference in day orders")
figure.add_vline(x=0, line_dash="dash", line_color="#6b7089")
figure.update_yaxes(autorange="reversed")
chart(figure.update_traces(marker=dict(color=NIGHT, size=10)), height=320)

section("The two groups", "Customers who ordered at least once before the launch")
show(groups.replace({"night_user": "Night users", "other": "Others"}),
     {"group": "Group", "customers": "Customers", "pre": "Before launch", "post": "Since launch", "change": "Change"},
     count=["Customers"], precise=["Before launch", "Since launch", "Change"])
st.caption("Night users chose to order at night, so the comparisons are associations. New customers with no "
           "pre-launch history are left out. Only the fee test was randomised.")
