import streamlit as st

from metrics import rupees
from ui import LOSS, callout, cards, page_header, section, steps, table

page_header("Decision", "Are late-night orders making or losing money?")

# Always all data since launch, so filters cannot change the headline
night = table("statement").set_index("period").loc["night"]
summary = table("experiment_summary").iloc[0]
policy = table("fee_scenarios").set_index("policy").night_contribution_rs
spread = table("uncertainty").set_index("city")
worst = spread.drop("All cities").nsmallest(2, "night_cm_per_order").index.tolist()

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
steps(["Charge the night delivery fee again.",
       f"Review {worst[0]} and {worst[1]} night stores first.",
       "Raise night order volume and cut night rider cost."])
st.caption("Risk: only 8 weeks of data, and closing nights could also cost some day orders.")

section("Explore the evidence")
one, two, three = st.columns(3)
one.page_link("views/performance.py", label="Key figures", icon=":material/dashboard:")
two.page_link("views/economics.py", label="Why night loses money", icon=":material/payments:")
three.page_link("views/experiment.py", label="Free delivery test", icon=":material/science:")
