"""Zippto Night Owl dashboard:  streamlit run app.py"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
import config as cfg
from ui import ASSETS, BANDS, DATA, GROUP_NAMES, brand_header, footer, load_orders

st.set_page_config(page_title="Zippto Night Owl", page_icon=str(ASSETS / "icon.svg"), layout="wide",
                   initial_sidebar_state="expanded")
st.logo(str(ASSETS / "logo.svg"), icon_image=str(ASSETS / "icon.svg"), size="large")

if not (DATA / "orders.csv.gz").exists():
    st.error("Dashboard data is missing. Run:  python run_dashboard_data.py")
    st.stop()

data = load_orders()
weeks = [pd.Timestamp(w) for w in sorted(data.week_start.unique())]
version = st.session_state.setdefault("version", 0)      # a new version gives fresh, default filters


def reset():
    st.session_state["version"] += 1


def week_label(week):
    return f"Week {weeks.index(week) + 1} · {week:%d %b} – {week + pd.Timedelta(days=6):%d %b}"


main_pages = [
    st.Page("views/decision.py", title="Decision", icon=":material/gavel:", default=True),
    st.Page("views/performance.py", title="Key figures", icon=":material/dashboard:"),
    st.Page("views/economics.py", title="Economics", icon=":material/payments:"),
    st.Page("views/stores.py", title="Stores", icon=":material/storefront:"),
    st.Page("views/customers.py", title="Customers", icon=":material/group:"),
    st.Page("views/experiment.py", title="Experiment", icon=":material/science:"),
    st.Page("views/data.py", title="Data", icon=":material/verified:"),
]
bonus_pages = [
    st.Page("views/night_users.py", title="Night users by day", icon=":material/wb_sunny:"),
    st.Page("views/outlook.py", title="4-week forecast", icon=":material/trending_up:"),
    st.Page("views/ask_data.py", title="Ask the data", icon=":material/chat:"),
]
pages = st.navigation({"": main_pages, "Bonus": bonus_pages}, position="top")
FULL_DATA = ["Decision", "Data"] + [p.title for p in bonus_pages]     # pages that ignore filters

# The filters live here, so they stay the same when you change page
launch = weeks.index(cfg.LAUNCH)
periods = {"Since night launch": (weeks[launch], weeks[-1]), "Last 4 weeks": (weeks[-4], weeks[-1]),
           "Before launch": (weeks[0], weeks[launch - 1]), "All 16 weeks": (weeks[0], weeks[-1]),
           "Custom range": None}
names = ["period", "from", "to", "city", "band", "group"]
key = {name: f"{name}_{version}" for name in names}
defaults = ["Since night launch", weeks[launch], weeks[-1], [], [], []]
# Writing each value back keeps it when a page without filters is open
for name, default in zip(names, defaults):
    st.session_state[key[name]] = st.session_state.get(key[name], default)

side = st.sidebar
if pages.title in FULL_DATA:
    side.info("This page always uses the full data. Filters appear on the analysis pages.")
else:
    side.markdown("#### Filters")
    period = side.radio("Period", list(periods), key=key["period"])
    if periods[period] is None:
        side.selectbox("From", weeks, format_func=week_label, key=key["from"])
        side.selectbox("To", weeks, format_func=week_label, key=key["to"])

period = st.session_state[key["period"]]
picked = sorted([st.session_state[key["from"]], st.session_state[key["to"]]])
span = periods[period] or (picked[0], picked[1])


def pills(label, options, name, shown=str):
    side.pills(label, options, selection_mode="multi", format_func=shown, key=key[name])


if pages.title not in FULL_DATA:
    side.caption(f"{span[0]:%d %b} – {span[1] + pd.Timedelta(days=6):%d %b %Y} · "
                 f"{weeks.index(span[1]) - weeks.index(span[0]) + 1} weeks")
    pills("City", sorted(data.city.unique()), "city")
    pills("Hour of day (IST)", list(BANDS), "band", BANDS.get)
    pills("Test group", list(GROUP_NAMES), "group", GROUP_NAMES.get)
    side.caption("Nothing selected means everything is included.")
    side.button("Reset filters", on_click=reset, width="stretch", icon=":material/restart_alt:")

st.session_state["filters"] = {"weeks": span, "city": st.session_state[key["city"]],
                               "hour_band": st.session_state[key["band"]],
                               "experiment_group": st.session_state[key["group"]]}

brand_header(weeks[0], weeks[-1] + pd.Timedelta(days=6))
pages.run()
footer()
