import plotly.graph_objects as go
import streamlit as st

from ui import NIGHT, cards, chart, page_header, section, show, table

page_header("4-week forecast", "Night orders for the 28 nights after the data ends")

daily, history = table("forecast_daily"), table("forecast_history")
models, city = table("forecast_models"), table("forecast_city")
best = models.iloc[0]

cards([("Forecast, 28 nights", f"{daily.forecast.sum():,.0f} orders", f"About {daily.forecast.mean():,.0f} a night"),
       ("Chosen method", best.model, "Lowest error on unseen nights"),
       ("Typical error", f"{best.wape_pct:.1f}%", "Weighted absolute percentage error")])

figure = go.Figure()
figure.add_scatter(x=history.date, y=history.night_orders, name="Actual", line=dict(color="#1b1f33"))
figure.add_scatter(x=daily.date, y=daily.high, line=dict(width=0), showlegend=False, hoverinfo="skip")
figure.add_scatter(x=daily.date, y=daily.low, line=dict(width=0), fill="tonexty",
                   fillcolor="rgba(91,69,224,.18)", name="80% range")
figure.add_scatter(x=daily.date, y=daily.forecast, name="Forecast", line=dict(color=NIGHT))
figure.update_layout(title="Night orders per night, all cities")
chart(figure, dates=True)

section("Will demand cover the stores?", "Forecast orders per store-night against each city's break-even")
show(city, {"city": "City", "night_orders_28_days": "Orders, 28 nights", "night_stores": "Night stores",
            "orders_per_store_night": "Per store-night", "needed_to_break_even": "Needed to break even"},
     count=["Orders, 28 nights", "Night stores"], number=["Per store-night", "Needed to break even"])

section("How the method was chosen", "Each method forecast nights it had not seen")
show(models, {"model": "Method", "mae": "Mean error (orders)", "wape_pct": "Error %", "bias": "Bias"},
     number=["Mean error (orders)", "Bias"], percent=["Error %"])
st.caption("Only 56 nights of history, with no holidays, weather or marketing. The error shown is from the same "
           "tests used to pick the method, so expect somewhat worse in practice.")
