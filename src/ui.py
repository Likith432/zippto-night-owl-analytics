"""The dashboard's look and shared pieces: data loading, header, cards, charts and tables."""
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

import config as cfg
from metrics import rupees, select

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "dashboard"
ASSETS = ROOT / "assets"
NIGHT, DAY, LOSS, GAIN, INK, MUTED = "#5b45e0", "#f2a33c", "#d94b5a", "#1f9d6b", "#1b1f33", "#6b7089"
PERIOD_COLOURS = {"Night": NIGHT, "Day": DAY}
GROUP_NAMES = {"control": "Control", "free_delivery": "Free delivery"}
BANDS = {"Night (00-04)": "Night 00–04", "Morning (06-12)": "Morning 06–12",
         "Afternoon (12-17)": "Afternoon 12–17", "Evening (17-24)": "Evening 17–24"}

CSS = """
<style>
.block-container {padding: 4.5rem 2rem 2rem; max-width: 1200px;}
.brand {display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px;
  padding:10px 18px; border-radius:14px; color:#fff; margin-bottom:10px;
  background:linear-gradient(110deg,#17143a 0%,#2f2675 60%,#5b45e0 100%);}
.brand-left {display:flex; align-items:center; gap:14px;}
.brand svg {width:36px; height:36px;}
.brand-name {font-size:1.2rem; font-weight:800; line-height:1.15;}
.brand-sub {font-size:.78rem; color:#cfcaf5;}
.badges {display:flex; gap:8px; flex-wrap:wrap;}
.badge {background:rgba(255,255,255,.13); border:1px solid rgba(255,255,255,.22); border-radius:999px;
  padding:5px 12px; font-size:.78rem; white-space:nowrap;}
.page-title {font-size:1.45rem; font-weight:750; color:#1b1f33; margin:6px 0 0;}
.page-sub {color:#6b7089; font-size:.93rem; margin-bottom:4px;}
.section {font-size:1.05rem; font-weight:700; color:#1b1f33; border-left:4px solid #5b45e0;
  padding-left:10px; margin:14px 0 4px;}
.section small {display:block; font-weight:400; color:#6b7089; font-size:.82rem;}
.chips {display:flex; gap:6px; flex-wrap:wrap; margin:2px 0 6px;}
.chip {background:#eae7fc; color:#3b2bb0; border-radius:999px; padding:3px 11px; font-size:.78rem; font-weight:600;}
.grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; margin:4px 0 8px;}
.card {background:#fff; border:1px solid #e4e6f1; border-top:4px solid var(--tone); border-radius:12px;
  padding:13px 16px; box-shadow:0 1px 3px rgba(27,31,51,.06);}
.card-label {font-size:.74rem; text-transform:uppercase; letter-spacing:.06em; color:#6b7089; font-weight:700;}
.card-value {font-size:1.6rem; font-weight:800; color:#1b1f33; line-height:1.3;}
.card-note {font-size:.8rem; color:#6b7089; line-height:1.35;}
.callout {background:#fff; border:1px solid #e4e6f1; border-left:6px solid var(--tone); border-radius:12px;
  padding:14px 18px; margin:6px 0 10px;}
.callout-title {font-weight:800; font-size:1.08rem; color:#1b1f33;}
.callout-text {color:#3d4260; font-size:.92rem; margin-top:3px;}
.foot {color:#8a8fa8; font-size:.76rem; border-top:1px solid #e0e2ef; padding-top:10px; margin-top:24px;}
[class*="st-key-chart"] {background:#fff; border:1px solid #e4e6f1; border-radius:12px; padding:8px 10px;}
.grid {gap:14px; margin:6px 0 14px;}
.grid.small .card {border-top-width:1px; padding:10px 14px;}
.grid.small .card-value {font-size:1.2rem;}
.steps {background:#fff; border:1px solid #e4e6f1; border-radius:12px; padding:6px 18px;}
.step {display:flex; gap:12px; padding:10px 0; border-bottom:1px solid #eef0f7; font-size:.93rem; color:#1b1f33;}
.step:last-child {border-bottom:0;}
.step b {flex:0 0 26px; height:26px; border-radius:50%; background:#5b45e0; color:#fff; text-align:center; line-height:26px;}
[class*="st-key-view_"] {margin:4px 0 10px;}
[class*="st-key-view_"] button {padding:8px 20px; font-weight:650; background:#fff;}
[class*="st-key-view_"] button[data-testid$="segmented_controlActive"] {background:#5b45e0; border-color:#5b45e0; color:#fff;}
[data-testid="stPageLink"] a {background:#fff; border:1px solid #d9d6f5; border-radius:10px; padding:8px 14px;}
[data-testid="stPageLink"] a:hover {border-color:#5b45e0; background:#eae7fc;}
</style>
"""


def _html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def _week(dates):
    return dates - pd.to_timedelta(dates.dt.dayofweek, unit="D")


# cache_resource hands every page the same object, without copying 317,000 rows on each click.
# Pages must therefore never change these frames in place.
@st.cache_resource(show_spinner="Loading orders…")
def load_orders():
    text = ["order_id", "customer_id", "store_id", "city", "experiment_group"]
    d = pd.read_csv(DATA / "orders.csv.gz", parse_dates=["order_date"],
                    dtype={c: "category" for c in text[1:]})
    d["week_start"] = _week(d.order_date)
    hour_band = {h: name for name, hours in cfg.HOUR_BANDS.items() for h in hours}
    d["hour_band"] = d.order_hour.map(hour_band).astype("category")
    return d


@st.cache_resource
def load_store_nights():
    s = pd.read_csv(DATA / "store_nights.csv", parse_dates=["order_date_ist"])
    s["week_start"] = _week(s.order_date_ist)
    return s


@st.cache_data
def table(name):
    return pd.read_csv(DATA / f"{name}.csv")


# ---------- page furniture ----------
def brand_header(first, last):
    logo = (ASSETS / "icon.svg").read_text(encoding="utf-8")
    badges = "".join(f'<span class="badge">{b}</span>' for b in
                     (f"Data: {first:%d %b} – {last:%d %b %Y}", "4 cities", "Night launch: 28 Sep", "IST · ₹"))
    _html(CSS + f'<div class="brand"><div class="brand-left">{logo}<div>'
          '<div class="brand-name">Zippto Night Owl</div>'
          '<div class="brand-sub">Late-night delivery profitability dashboard</div></div></div>'
          f'<div class="badges">{badges}</div></div>')


def footer():
    _html('<div class="foot">Zippto Night Owl analytics · Delivered, de-duplicated, non-test orders · '
          'Night = 00:00–04:00 IST · Contribution = net revenue − rider − packaging − night store cost</div>')


def page_header(title, subtitle):
    st.session_state["charts"] = 0
    _html(f'<div class="page-title">{escape(title)}</div><div class="page-sub">{escape(subtitle)}</div>')


def section(title, note=""):
    _html(f'<div class="section">{escape(title)}<small>{escape(note)}</small></div>')


def cards(items, small=False):
    """items: (label, value, note) or (label, value, note, colour)."""
    items = [tuple(v.replace("−₹", "−\u2060₹") for v in item) for item in items]
    boxes = "".join(
        f'<div class="card" style="--tone:{item[3] if len(item) > 3 else NIGHT}">'
        f'<div class="card-label">{escape(item[0])}</div><div class="card-value">{escape(item[1])}</div>'
        f'<div class="card-note">{escape(item[2])}</div></div>' for item in items)
    _html(f'<div class="grid{" small" if small else ""}">{boxes}</div>')


def callout(title, text, colour=NIGHT):
    _html(f'<div class="callout" style="--tone:{colour}"><div class="callout-title">{escape(title)}</div>'
          f'<div class="callout-text">{escape(text)}</div></div>')


def steps(items):
    rows = "".join(f'<div class="step"><b>{i}</b><span>{escape(t)}</span></div>' for i, t in enumerate(items, 1))
    _html(f'<div class="steps">{rows}</div>')


def views(name, options):
    """Buttons that switch between parts of a page. Only the chosen part is drawn."""
    chosen = st.segmented_control(name, options, default=options[0], key=f"view_{name}",
                                  label_visibility="collapsed")
    return chosen or options[0]


def tone(value):
    return LOSS if value < 0 else GAIN


# ---------- filters ----------
def filters():
    return st.session_state["filters"]


def selection():
    """Orders matching the sidebar filters, with chips showing them. Stops the page if there are none."""
    f = filters()
    d = select(load_orders(), f["weeks"], f["city"], f["hour_band"], f["experiment_group"])
    first, last = f["weeks"]
    chips = [f"{first:%d %b} – {last + pd.Timedelta(days=6):%d %b}",
             ", ".join(f["city"]) or "All cities",
             ", ".join(BANDS[b] for b in f["hour_band"]) or "All hours",
             ", ".join(GROUP_NAMES[g] for g in f["experiment_group"]) or "Both test groups"]
    _html('<div class="chips">' + "".join(f'<span class="chip">{escape(c)}</span>' for c in chips) + "</div>")
    if d.empty:
        st.warning("No orders match these filters. Night delivery only began on 28 September. "
                   "Try Reset filters in the sidebar.")
        footer()
        st.stop()
    if first < cfg.LAUNCH:
        st.info("This period includes weeks before the 28 September launch, when there were no night orders.")
    return d


def with_period(d):
    return d.assign(period=d.is_night.map({True: "Night", False: "Day"}))


# ---------- charts and tables ----------
def chart(figure, height=380, dates=False):
    figure.update_layout(
        template="plotly_white", height=height, margin=dict(l=10, r=10, t=72, b=10),
        font=dict(size=12, color=INK), title=dict(x=0.01, y=0.97, font=dict(size=15)),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1, title_text=""),
        paper_bgcolor="white", plot_bgcolor="white", hoverlabel=dict(bgcolor="white", font_size=12))
    figure.update_yaxes(gridcolor="#eef0f7", zerolinecolor="#b9bdd1")
    if dates:
        figure.update_xaxes(tickformat="%d %b", hoverformat="%d %b %Y")
    st.session_state["charts"] = st.session_state.get("charts", 0) + 1
    with st.container(key=f"chart{st.session_state['charts']}"):
        st.plotly_chart(figure, theme=None, config={"displayModeBar": False})


FORMATS = {"money": rupees, "percent": lambda v: f"{v:.2f}%", "count": lambda v: f"{v:,.0f}",
           "number": lambda v: f"{v:,.1f}", "precise": lambda v: f"{v:,.4f}"}


def show(frame, names=None, money=(), percent=(), count=(), number=(), precise=(), signed=()):
    """A table with readable headings, one format per column type, and losses in red."""
    out = frame.rename(columns=names or {})
    kinds = {"money": money, "percent": percent, "count": count, "number": number, "precise": precise}
    formats = {column: FORMATS[kind] for kind, columns in kinds.items() for column in columns if column in out}
    style = out.style.format(formats, na_rep="–")
    red = [c for c in signed if c in out]
    if red:
        style = style.map(lambda v: f"color:{LOSS};font-weight:600" if v < 0 else "", subset=red)
    st.dataframe(style, hide_index=True, width="stretch")
