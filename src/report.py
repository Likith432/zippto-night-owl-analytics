"""The submission report (PDF): CFO memo first, then the evidence. Every number comes from the data."""
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

import config as cfg
from cleaning import read, standard_city
from metrics import WATCH_AT, breakdown, kpis, rupees, store_actions, store_scorecard

DATA = cfg.ROOT / "data" / "dashboard"
PDF = cfg.ROOT / "Zippto_Night_Owl_Report.pdf"
REPO = "https://github.com/Likith432/zippto-night-owl-analytics"
PURPLE = colors.HexColor("#2f2675")

FONTS = matplotlib.get_data_path() + "/fonts/ttf/"          # DejaVu has the rupee sign
for name, file in [("Body", "DejaVuSans.ttf"), ("Bold", "DejaVuSans-Bold.ttf"), ("Mono", "DejaVuSansMono.ttf")]:
    pdfmetrics.registerFont(TTFont(name, FONTS + file))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Bold", italic="Body", boldItalic="Bold")

TEXT = ParagraphStyle("text", fontName="Body", fontSize=9, leading=12.5, spaceAfter=4)
H1 = ParagraphStyle("h1", parent=TEXT, fontName="Bold", fontSize=15, leading=19, textColor=PURPLE, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=TEXT, fontName="Bold", fontSize=10.5, textColor=PURPLE, spaceBefore=7,
                    keepWithNext=1)
CELL = ParagraphStyle("cell", parent=TEXT, fontSize=7.8, leading=10, spaceAfter=0)
CODE = ParagraphStyle("code", fontName="Mono", fontSize=6.8, leading=8.4, spaceAfter=6)


def p(text, style=TEXT):
    return Paragraph(text, style)


def bullets(items):
    return [p(f"• {item}") for item in items]


def grid(frame, widths=None):
    escape = lambda v: str(v).replace("&", "&amp;").replace("<", "&lt;")
    rows = [[p(f"<b>{escape(c)}</b>", CELL) for c in frame.columns]]
    rows += [[p(escape(v), CELL) for v in row] for row in frame.itertuples(index=False)]
    total = A4[0] - 80
    widths = [total * w / sum(widths) for w in widths] if widths else [total / len(frame.columns)] * len(frame.columns)
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9cbe0")),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eae7fc")),
                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return table


def picture(figure, height):
    buffer = io.BytesIO()
    figure.tight_layout()
    figure.savefig(buffer, format="png", dpi=170)
    plt.close(figure)
    buffer.seek(0)
    return Image(buffer, width=A4[0] - 80, height=height)


def load():
    t = {f.name.split(".")[0]: pd.read_csv(f) for f in DATA.glob("*.csv")}
    t["orders"] = pd.read_csv(DATA / "orders.csv.gz", parse_dates=["order_date"])
    t["orders"]["week_start"] = t["orders"].order_date - pd.to_timedelta(t["orders"].order_date.dt.dayofweek, unit="D")
    t["store_nights"] = pd.read_csv(DATA / "store_nights.csv", parse_dates=["order_date_ist"])
    t["store_nights"]["week_start"] = (t["store_nights"].order_date_ist
                                       - pd.to_timedelta(t["store_nights"].order_date_ist.dt.dayofweek, unit="D"))
    return t


def facts(t):
    o = t["orders"]
    post = o[o.is_post_launch]
    night, day = post[post.is_night], post[~post.is_night]
    raw = read("orders", usecols=["order_id", "created_at"])
    effects = t["effects"].set_index("metric")
    nights = t["store_nights"]
    stores = store_actions(store_scorecard(o, nights, (nights.week_start.min(), o.week_start.max()), []))
    return {"o": o, "post": post, "n": kpis(night), "d": kpis(day), "night": night,
            "city_gmv": post.groupby("city").net_gmv.sum().sort_values(ascending=False),
            "city_cm": night.groupby("city").contribution.mean().sort_values(),
            "duplicates": int(raw.order_id.duplicated().sum()),
            "utc": int(raw.created_at.str.endswith("Z").sum()),
            "effects": effects, "freq": effects.loc["Night orders per user"],
            "summary": t["experiment_summary"].iloc[0], "stores": stores}


def plan(f, t):
    """Night result for Bengaluru and Mumbai only, everyone paying the fee, over the same 8 weeks.

    Per-user money comes from the randomised control group, so it already allows for fewer orders.
    """
    night = f["night"]
    before_store = (night.contribution + night.store_cost).groupby(night.customer_id).sum()
    users = read("experiment_assignment")[["customer_id", "experiment_group"]].merge(
        read("customers")[["customer_id", "city"]], on="customer_id")
    users["city"] = standard_city(users.city)
    users["money"] = users.customer_id.map(before_store).fillna(0)
    keep = ["Bengaluru", "Mumbai"]
    per_user = users[users.experiment_group == "control"].groupby("city").money.mean()
    earned = (per_user * users.city.value_counts()).reindex(keep).sum()
    cost = t["store_nights"].query("city in @keep").store_cost.sum()
    return earned - cost


# ---------- the 12 answers ----------
def answers(f):
    n, d, freq = f["n"], f["d"], f["freq"]
    cities = ", ".join(f"{i}. {c} {rupees(v, True)}" for i, (c, v) in enumerate(f["city_gmv"].items(), 1))
    worst, worst_cm = f["city_cm"].index[0], f["city_cm"].iloc[0]
    share = 100 * f["post"].is_night.mean()
    # file stem: (question, answer shown, numbers the SQL result must contain)
    return {
        "q01_delivered_orders": ("Delivered orders after cleaning", f"{len(f['o']):,}", [len(f["o"])]),
        "q02_net_gmv_by_city": ("Net GMV by city since launch", cities, list(f["city_gmv"])),
        "q03_night_order_share": ("Night share of orders", f"{share:.2f}%", [share]),
        "q04_average_order_value": ("AOV, night and day", f"Night {rupees(n['aov'])}, day {rupees(d['aov'])}",
                                    [n["aov"], d["aov"]]),
        "q05_on_time_rate": ("On-time %, night and day", f"Night {n['on_time']:.2f}%, day {d['on_time']:.2f}%",
                             [n["on_time"], d["on_time"]]),
        "q06_contribution_margin": ("Contribution margin per order",
                                    f"Night {rupees(n['cm_per_order'])}, day {rupees(d['cm_per_order'])}",
                                    [n["cm_per_order"], d["cm_per_order"]]),
        "q07_worst_city_at_night": ("Most negative city at night", f"{worst}, {rupees(worst_cm)} per order", [worst_cm]),
        "q08_night_repeat_rate": ("Night repeat rate", f"{n['repeat_rate']:.2f}%", [n["repeat_rate"]]),
        "q09_refund_rate": ("Refund rate, night and day",
                            f"Night {n['refund_rate']:.2f}%, day {d['refund_rate']:.2f}%",
                            [n["refund_rate"], d["refund_rate"]]),
        "q10_duplicate_rows": ("Duplicate rows removed", f"{f['duplicates']:,}", [f["duplicates"]]),
        "q11_utc_rows": ("Raw rows stamped in UTC", f"{f['utc']:,}", [f["utc"]]),
        "q12_experiment_frequency": ("Night orders per assigned user",
                                     f"Free delivery {freq.free_delivery:.4f}, control {freq.control:.4f}, "
                                     f"lift {freq.lift_pct:+.2f}%", [freq.lift_pct]),
    }


def check_against_sql(found):
    """If run_sql.py has been run, every number in the report must appear in its results."""
    folder = cfg.OUTPUTS / "sql_answers"
    checked = 0
    for stem, (_, _, expected) in found.items():
        path = folder / f"{stem}.csv"
        if not path.exists():
            continue
        values = pd.read_csv(path).select_dtypes("number").to_numpy().ravel()
        for value in expected:
            if not (abs(values - value) <= 0.01).any():
                raise SystemExit(f"Report and SQL disagree on {stem}: {value} not in {path}")
        checked += 1
    return checked


# ---------- pages ----------
def memo(f, t):
    n, s, freq = f["n"], f["summary"], f["freq"]
    policy = t["fee_scenarios"].set_index("policy").night_contribution_rs
    week = t["weekly_lift"].set_index("week").lift_pct
    count = f["stores"].action.value_counts()
    before_store = (n["contribution"] + n["store_cost"]) / n["orders"]
    total = t["incremental"].set_index("period").loc["All hours"]
    planned = plan(f, t)
    return [
        p("CFO memo: should Zippto keep delivering after midnight?", H1),
        p("8 weeks from 28 September 2026, 4 cities. All figures are contribution, before central overheads."),
        p("Decision", H2),
        p(f"<b>Do not expand night delivery as it runs today.</b> End blanket free delivery now. Keep nights "
          f"on trial in Bengaluru and Mumbai, and pause them in Gurugram and Hyderabad for 30 days."),
        p("Three pieces of evidence", H2),
        *bullets([
            f"<b>Night loses money.</b> {rupees(n['cm_per_order'])} per order ({rupees(n['contribution'], True)} in "
            f"total), against {rupees(f['d']['cm_per_order'])} by day. An order covers its rider and packaging "
            f"({rupees(before_store)} left over) but not the store's ₹2,300 a night. Only {count.get('Keep open', 0)} "
            f"of {len(f['stores'])} night stores made money.",
            f"<b>Free delivery did not pay.</b> Night orders rose {freq.lift_pct:.1f}%, but {s.breakeven_lift_pct:.0f}% "
            f"was needed. Across all hours it cost {rupees(abs(total.incremental_rs), True)} (95% range "
            f"₹{abs(total.ci_high_rs) / 1e5:.2f} L to ₹{abs(total.ci_low_rs) / 1e5:.2f} L). The lift faded from "
            f"{week[1]:.0f}% in week 1 to {abs(week[8]):.0f}% in week 8.",
            f"<b>The problem is concentrated.</b> Margin per night order: "
            + ", ".join(f"{c} {rupees(v)}" for c, v in f["city_cm"].sort_values(ascending=False).items()) + ".",
        ]),
        p("What it is worth (same 8 weeks)", H2),
        grid(pd.DataFrame([["As run (half of users free)", rupees(policy["As run (half free)"], True)],
                           ["Charge everyone, all 4 cities", rupees(policy["Nobody gets free delivery"], True)],
                           ["Charge everyone, Bengaluru and Mumbai only", f"₹{planned:,.0f}"]],
                          columns=["Option", "Night contribution"]), [3, 1]),
        p("The last line assumes paused stores cost nothing and no day orders are lost. It is an estimate, "
          "not a tested result."),
        p(f"<b>The plan would have turned a {rupees(abs(policy['As run (half free)']), True)} night loss into about "
          f"₹{abs(planned):,.0f} {'profit' if planned > 0 else 'loss'}.</b>"),
        p("Next 30 days", H2),
        *bullets(["Charge the night fee to everyone.",
                  "Pause night delivery in Gurugram and Hyderabad. Track day orders there against Bengaluru and Mumbai.",
                  "In Bengaluru and Mumbai, review each store weekly against its break-even order count.",
                  "Expand again only if stores stay above break-even for 4 weeks in a row."]),
        p("Risks", H2),
        *bullets(["Only 8 weeks of data, with a launch effect still wearing off.",
                  "Closing nights may lose day orders or customers; this data cannot measure that.",
                  "Rider and store costs are flat rates from the cost sheet. Refunds are not deducted in the "
                  "margin, so the true night result is somewhat worse."]),
    ]


def quality(f, t):
    issues = t["issues"][["issue", "raw_rows_affected", "fix", "count_before", "count_after"]]
    issues.columns = ["Issue", "Raw rows", "Fix", "Before", "After"]
    flow = t["waterfall"].set_axis(["Step", "Rows removed", "Rows left"], axis=1)
    impact = t["fix_impact"].set_axis(["If this is skipped", "Delivered", "Night %", "Night AOV", "Day AOV"], axis=1)
    return [p("1. Data quality", H1), grid(issues, [3, 1, 2.4, 1, 1]),
            p("Raw rows to delivered orders", H2), grid(flow, [3, 1, 1]),
            p("Why the fixes matter", H2), grid(impact, [2.6, 1, 1, 1, 1])]


def economics(f, t):
    s = t["statement"].set_index("period").T
    lines = ["orders", "gmv", "discount", "goods_margin", "delivery_fees", "rider_cost", "packaging_cost",
             "store_cost", "contribution"]
    per = [[name.replace("_", " ").capitalize()]
           + [f"{s.loc[name, c]:,.0f}" if name == "orders" else rupees(s.loc[name, c] / s.loc["orders", c])
              for c in ("night", "day")] for name in lines]
    bands = dict((h, b) for b, hours in cfg.HOUR_BANDS.items() for h in hours)
    cells = f["post"].assign(band=f["post"].order_hour.map(bands))
    cells = breakdown(cells, ["band", "city"]).pivot(index="band", columns="city", values="cm_per_order")
    cells = cells.reindex([b for b in cfg.HOUR_BANDS if b in cells.index])
    cells = cells.apply(lambda col: col.map(rupees)).rename_axis("Hour band").reset_index()
    levers = t["breakeven"].set_axis(["Lever (on its own)", "Today", "Needed to break even"], axis=1)
    return [p("2. Unit economics", H1),
            p("Net revenue = 22% of (GMV − discount) + delivery fee. Contribution = net revenue − rider − packaging "
              "− night store cost. Store cost includes store-nights with no orders."),
            grid(pd.DataFrame(per, columns=["Per order", "Night", "Day"]), [2, 1, 1]),
            p("Contribution per order by hour band and city", H2), grid(cells),
            p("<b>Night orders are not margin-positive.</b>"),
            p("Break-even levers", H2), grid(levers, [3, 1, 1.4])]


def question_table(found):
    rows = [[i, q, a] for i, (q, a, _) in enumerate(found.values(), 1)]
    out = [p("3. The 12 questions", H1), grid(pd.DataFrame(rows, columns=["#", "Question", "Answer"]), [0.4, 2.2, 4]),
           p("Queries (DuckDB; tables and views are defined in sql/schema.sql)", H2)]
    for i, stem in enumerate(found, 1):
        query = (cfg.ROOT / "sql" / "questions" / f"{stem}.sql").read_text(encoding="utf-8").strip()
        out.append(KeepTogether([p(f"<b>Q{i}</b>", CELL), Preformatted(query, CODE)]))
    return out


def experiment(f, t):
    balance = t["balance"].copy()
    balance["smd"] = balance.smd.map(lambda v: "–" if pd.isna(v) else f"{v:.3f}")
    balance["p_value"] = balance.p_value.map("{:.3f}".format)
    balance.columns = ["Check before launch", "Standardised difference", "p-value"]
    e = t["effects"]
    small = lambda v: "–" if pd.isna(v) else "<0.001" if v < 0.001 else f"{v:.3f}"
    effects = pd.DataFrame({
        "Metric": e.metric, "Control": e.control.map("{:,.3f}".format), "Free": e.free_delivery.map("{:,.3f}".format),
        "Difference (95% range)": [f"{r.difference:+.3f} ({r.ci_low:+.3f} to {r.ci_high:+.3f})" for r in e.itertuples()],
        "p": e.p_value.map(small), "p (Holm)": e.p_holm.map(small)})
    w = t["weekly_lift"]
    figure, axis = plt.subplots(figsize=(8, 2.8))
    axis.errorbar(w.week, w.lift_pct, yerr=[w.lift_pct - w.ci_low_pct, w.ci_high_pct - w.lift_pct],
                  marker="o", capsize=3, color="#5b45e0")
    axis.axhline(0, color="black", linewidth=0.8)
    axis.set(xlabel="Week since launch", ylabel="Lift in night orders (%)")
    return [p("4. Free delivery experiment", H1),
            p("Customers were randomised, so the customer is the unit of analysis; users with no orders count as zero."),
            grid(balance, [3, 1.5, 1]), p("Effects", H2), grid(effects, [2.6, 1, 1, 2.6, .8, .8]),
            p("Novelty effect", H2), picture(figure, 170),
            p("Could this be wrong?", H2),
            *bullets(["The lift shrank week by week, so the 8-week average overstates the lasting effect.",
                      "The test ran only 8 weeks, and customers in the two groups may share households or talk "
                      "to each other.",
                      "City differences are exploratory and are not strong enough to act on."])]


def rest(f, t, dashboard):
    stores = f["stores"]
    action = pd.DataFrame({"Store": stores.store_id, "City": stores.city,
                           "Orders/night": stores.orders_per_night.map("{:.1f}".format),
                           "Needed": stores.breakeven_orders_per_night.map("{:.1f}".format),
                           "Margin/order": stores.cm_per_order.map(rupees), "Action": stores.action})
    est = t["daytime_estimates"].round(3)
    est.columns = ["Estimate (day orders per customer per week)", "Difference", "Low", "High"]
    models = t["forecast_models"].round(2)
    models.columns = ["Method", "Mean error (orders)", "Error %", "Bias"]
    city = t["forecast_city"].round(1)
    city.columns = ["City", "Orders, 28 nights", "Night stores", "Per store-night", "Needed"]
    ai = (cfg.ROOT / "AI_JUDGMENT.md").read_text(encoding="utf-8")
    blocks = []
    for line in ai.splitlines():
        line = line.strip().replace("&", "&amp;").replace("<", "&lt;")
        if line.startswith("## "):
            blocks.append(p(line[3:], H2))
        elif line.startswith("- "):
            blocks.append(p("• " + line[2:]))
        elif line and not line.startswith("#"):
            blocks.append(p(line))
    return [p("5. Store action list", H1),
            p(f"Watch = loses money but has at least {WATCH_AT:.0%} of the orders it needs. That line is a judgement call."),
            grid(action),
            p("6. Dashboard", H1),
            p(f"Live dashboard: {dashboard}"), p(f"Code, SQL and notebooks: {REPO}"),
            p("Orders, GMV, AOV, margin per order, repeat rate and on-time %, filtered by city, hour band, week and "
              "test group, with drill-down to stores and orders."),
            p("7. Bonus: night users by day", H1), grid(est, [4, 1, 1, 1]),
            p("No clear difference. These comparisons are associations; only the fee test was randomised."),
            p("8. Bonus: 4-week night demand forecast", H1), grid(models, [3, 1.5, 1, 1]), Spacer(1, 6), grid(city),
            p(f"{t['forecast_daily'].forecast.sum():,.0f} night orders in the 28 days after the data ends. Based on "
              "56 nights only, with no holidays or weather."),
            p("9. Bonus: Ask the data", H1),
            p("A rule-based question box in the dashboard. It is not a language model. It uses the dashboard's own "
              "calculations and refuses questions containing words it does not know."),
            p("10. AI judgment", H1), *blocks]


def build(dashboard):
    t = load()
    f = facts(t)
    found = answers(f)
    checked = check_against_sql(found)
    story = memo(f, t)
    for part in (quality(f, t), economics(f, t), question_table(found), experiment(f, t), rest(f, t, dashboard)):
        story += [PageBreak(), *part]

    def number(canvas, doc):
        canvas.setFont("Body", 7)
        canvas.drawRightString(A4[0] - 40, 24, f"Zippto Night Owl · page {doc.page}")

    SimpleDocTemplate(str(PDF), pagesize=A4, leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=36,
                      title="Zippto Night Owl report", invariant=1).build(story, onFirstPage=number, onLaterPages=number)
    return checked
