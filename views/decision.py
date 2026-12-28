import streamlit as st

from metrics import WATCH_AT, rupees, store_actions, store_scorecard
from ui import LOSS, callout, cards, load_orders, load_store_nights, page_header, section, show, steps, table

page_header("Decision", "Are late-night orders making or losing money?")

# Always all data since launch, so filters cannot change the headline
night = table("statement").set_index("period").loc["night"]
summary = table("experiment_summary").iloc[0]
policy = table("fee_scenarios").set_index("policy").night_contribution_rs
spread = table("uncertainty").set_index("city")
worst = spread.drop("All cities").nsmallest(2, "night_cm_per_order").index.tolist()
orders = load_orders()
since_launch = (orders[orders.is_night].week_start.min(), orders.week_start.max())
stores = store_scorecard(orders, load_store_nights(), since_launch, [])
covering = int((stores.total_contribution >= 0).sum())
volume = table("breakeven").set_index("lever").loc["Night orders per store-night"]
as_run, no_free = policy["As run (half free)"], policy["Nobody gets free delivery"]

callout("Losing money. Do not expand night delivery as it runs today, and end blanket free delivery.",
        "All cities, 8 weeks since the 28 September launch.", LOSS)
cards([
    ("Night contribution", rupees(night.contribution / night.orders) + " / order",
     f"{rupees(night.contribution, True)} in 8 weeks", LOSS),
    ("Free delivery", f"{summary.observed_lift_pct:+.1f}% orders",
     f"Needed {summary.breakeven_lift_pct:+.0f}% to break even", LOSS),
    ("Even with no free delivery", rupees(policy["Nobody gets free delivery"], True),
     "Night would still have lost money", LOSS),
])

section("Next 30 days")
steps([f"Charge the night delivery fee to everyone. Over these 8 weeks that meant about "
       f"{rupees(no_free - as_run, True)} less loss.",
       f"Pause night delivery in {worst[0]} and {worst[1]} for 30 days and track day orders. Only {covering} "
       f"of {len(stores)} night stores covered its cost.",
       f"Set a 30-day target per store. Today it averages {volume.today:.0f} night orders a night; "
       f"break-even needs {volume.needed_to_break_even:.0f}.",
       "Keep a store open at night only if it is closing that gap."])
st.caption("Risk: only 8 weeks of data, and closing nights could also cost some day orders.")

section("Store action list", f"Watch = loses money but has at least {WATCH_AT:.0%} of the orders it needs")
show(store_actions(stores)[["store_id", "city", "orders_per_night", "breakeven_orders_per_night",
                            "cm_per_order", "action"]],
     {"store_id": "Store", "city": "City", "orders_per_night": "Orders per night",
      "breakeven_orders_per_night": "Needed", "cm_per_order": "Margin per order", "action": "Action"},
     money=["Margin per order"], number=["Orders per night", "Needed"], signed=["Margin per order"])

section("Explore the evidence")
one, two, three = st.columns(3)
one.page_link("views/performance.py", label="Key figures", icon=":material/dashboard:")
two.page_link("views/economics.py", label="Why night loses money", icon=":material/payments:")
three.page_link("views/experiment.py", label="Free delivery test", icon=":material/science:")
