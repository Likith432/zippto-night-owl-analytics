import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from metrics import WATCH_AT, breakdown, store_actions, store_scorecard
from ui import (views, cards, LOSS, NIGHT, PERIOD_COLOURS, chart, filters, load_orders, load_store_nights, page_header, section,
                selection, show, with_period)

page_header("Cities and stores", "Where should the business act first?")
d = selection()
names = {"orders": "Orders", "aov": "AOV", "cm_per_order": "Contribution / order",
         "contribution": "Contribution", "on_time": "On time"}
money = ["AOV", "Contribution / order", "Contribution"]

view = views("stores", ["Store break-even", "Drill-down"])
if view == "Store break-even":
    section("Which night stores cover their cost?", "Uses the period and city filters only")
    f = filters()
    score = store_scorecard(load_orders(), load_store_nights(), f["weeks"], f["city"])
    if score.empty:
        st.info("No night orders in these weeks.")
    else:
        figure = go.Figure()
        figure.add_bar(x=score.store_id, y=score.orders_per_night, name="Night orders per night", marker_color=NIGHT)
        figure.add_scatter(x=score.store_id, y=score.breakeven_orders_per_night, name="Needed to break even",
                           mode="markers", marker=dict(symbol="line-ew-open", size=26, color=LOSS))
        figure.update_layout(title=f"{int((score.total_contribution > 0).sum())} of {len(score)} night stores made money")
        chart(figure)
        section("What to do with each store",
                f"Keep if it covers its cost. Watch if it has {WATCH_AT:.0%} or more of break-even volume. "
                "Otherwise review for closure.")
        plan = store_actions(score)
        cards([(label, f"{(plan.action == label).sum()} stores", note) for label, note in
               [("Keep open", "Covers its cost"), ("Watch: 30-day target", "Close enough to fix"),
                ("Review for closure", "Far from break-even")]], small=True)
        columns = {"store_id": "Store", "city": "City", "action": "Action", "orders_per_night": "Orders / night",
                   "breakeven_orders_per_night": "Break-even / night", "extra_orders_needed": "Extra orders / night",
                   "cm_per_order": "Contribution / order", "total_contribution": "Total contribution"}
        show(plan[list(columns)], columns,
             number=["Orders / night", "Break-even / night", "Extra orders / night"],
             money=["Contribution / order", "Total contribution"],
             signed=["Contribution / order", "Total contribution"])
        st.download_button("Download action list (CSV)", plan[list(columns)].rename(columns=columns).to_csv(index=False),
                           "night_store_actions.csv", "text/csv", icon=":material/download:")
        st.caption("Closing a store also loses its orders and may cost some day orders, which this does not measure.")
else:
    section("Drill down", "City → store → day → orders")
    one, two, three = st.columns(3)
    city = one.selectbox("1. City", sorted(d.city.unique()))
    in_city = d[d.city == city]
    store = two.selectbox("2. Store", sorted(in_city.store_id.unique()))
    in_store = in_city[in_city.store_id == store]
    day = three.selectbox("3. Day", sorted(in_store.order_date.unique(), reverse=True),
                          format_func=lambda x: f"{x:%a %d %b %Y}")

    section(f"Stores in {city}")
    show(breakdown(in_city, "store_id")[["store_id", *names]], {"store_id": "Store", **names},
         money=money, count=["Orders"], percent=["On time"], signed=["Contribution / order", "Contribution"])
    daily = breakdown(with_period(in_store), ["order_date", "period"])
    chart(px.line(daily, x="order_date", y="cm_per_order", color="period", color_discrete_map=PERIOD_COLOURS,
                  title=f"{store}: contribution per order by day",
                  labels={"order_date": "", "cm_per_order": "₹ per order", "period": ""}), dates=True)
    section("Orders on the chosen day")
    columns = ["order_id", "order_hour", "gmv", "discount", "delivery_fee", "net_revenue", "rider_cost",
               "packaging_cost", "store_cost", "contribution", "is_on_time"]
    orders = in_store[in_store.order_date == day].sort_values("order_hour")[columns]
    show(orders, {"order_id": "Order", "order_hour": "Hour", "gmv": "GMV", "discount": "Discount",
                  "delivery_fee": "Fee", "net_revenue": "Net revenue", "rider_cost": "Rider", "packaging_cost": "Packaging",
                  "store_cost": "Store cost", "contribution": "Contribution", "is_on_time": "On time"},
         money=["GMV", "Discount", "Fee", "Net revenue", "Rider", "Packaging", "Store cost", "Contribution"],
         signed=["Contribution"])
    st.download_button("Download these orders (CSV)", orders.to_csv(index=False), f"{store}_orders.csv", "text/csv",
                       icon=":material/download:")
