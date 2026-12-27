import pandas as pd
import plotly.express as px
import streamlit as st

from metrics import breakdown, kpis, select
from ui import views, DAY, NIGHT, PERIOD_COLOURS, cards, chart, filters, load_orders, page_header, section, selection, show, with_period

page_header("Customers and delivery", "Is night becoming a habit, and is delivery reliable?")
d = with_period(selection())
night = d[d.is_night]

view = views("customers", ["Night habit", "Delivery reliability"])
if view == "Night habit":
    if len(night):
        k = kpis(night)
        # "also order by day" must ignore the hour filter, otherwise choosing Night would always give 0%
        f = filters()
        every_hour = select(load_orders(), f["weeks"], f["city"], [], f["experiment_group"])
        day_buyers = every_hour[~every_hour.is_night].customer_id.unique()
        also_day = 100 * night.customer_id.drop_duplicates().isin(day_buyers).mean()
        cards([("Night customers", f"{k['customers']:,}", "With at least one night order"),
               ("Night repeat rate", f"{k['repeat_rate']:.2f}%", "Placed 2 or more night orders"),
               ("Also order by day", f"{also_day:.2f}%", "Share of night customers", DAY)])

        counts = night.customer_id.value_counts()
        spread = counts[counts > 0].clip(upper=6).value_counts().sort_index()
        frame = pd.DataFrame({"Night orders": [str(i) if i < 6 else "6+" for i in spread.index],
                              "Customers": spread.values})
        left, right = st.columns(2)
        with left:
            figure = px.bar(frame, x="Night orders", y="Customers", title="How often night customers order")
            chart(figure.update_traces(marker_color=NIGHT))
        with right:
            buyers = night.groupby("week_start").customer_id.nunique().rename("Customers").reset_index()
            figure = px.line(buyers, x="week_start", y="Customers", markers=True, title="Night customers each week",
                             labels={"week_start": ""})
            chart(figure.update_traces(line_color=NIGHT).update_yaxes(rangemode="tozero"), dates=True)
        st.caption("Repeat use over 8 weeks is encouraging, but it cannot prove a lasting habit.")
    else:
        st.info("No night orders in this selection.")
else:
    st.warning("Not like for like: night is promised in 15 minutes and day in 10.")
    weekly = breakdown(d, ["week_start", "period"])
    left, right = st.columns(2)
    for column, value, title in ((left, "on_time", "Delivered on time (%)"),
                                 (right, "refund_rate", "Refund rate (% of GMV)")):
        with column:
            figure = px.line(weekly, x="week_start", y=value, color="period", markers=True, title=title,
                             color_discrete_map=PERIOD_COLOURS, labels={"week_start": "", value: "%", "period": ""})
            chart(figure.update_yaxes(rangemode="tozero"), dates=True)

    late = d.assign(minutes=d.delay_minutes.clip(-5, 10)).groupby(["period", "minutes"]).size().rename("n").reset_index()
    late["share"] = 100 * late.n / late.groupby("period").n.transform("sum")
    figure = px.bar(late, x="minutes", y="share", color="period", barmode="group", color_discrete_map=PERIOD_COLOURS,
                    title="Minutes after the promised time (0 or less is on time; ends include everything beyond)",
                    labels={"minutes": "Minutes late", "share": "% of orders", "period": ""})
    chart(figure)
    with st.expander("City-by-city table"):
        show(breakdown(d, ["city", "period"])[["city", "period", "orders", "on_time", "refund_rate", "aov"]],
             {"city": "City", "period": "Period", "orders": "Orders", "on_time": "On time",
              "refund_rate": "Refund rate", "aov": "AOV"},
             money=["AOV"], count=["Orders"], percent=["On time", "Refund rate"])
