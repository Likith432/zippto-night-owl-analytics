import streamlit as st

from ui import views, DATA, GAIN, cards, page_header, section, show, table

page_header("Data and definitions", "Can these numbers be trusted? Sidebar filters do not apply to this page.")
checks = table("checks")
matched = (DATA / "sql_match.csv").exists()
items = [("Checks passed", f"{(checks.result == 'PASS').sum()} of {len(checks)}",
          "Cleaning and reconciliation", GAIN)]
if matched:
    match = table("sql_match")
    items.append(("Figures equal to SQL", f"{int(match['match'].sum())} of {len(match)}",
                  "Dashboard against the SQL answers", GAIN))
cards(items)

view = views("data", ['Definitions', 'Data quality', 'Verification'])
if view == "Definitions":
    st.markdown("""
| Term | Meaning |
|---|---|
| Night | Placed 00:00 to 04:00 IST. Day is everything else |
| Since launch | On or after 28 September 2026 |
| Orders | Delivered, non-test, de-duplicated |
| GMV | Order value before discounts and refunds |
| Net GMV | GMV minus refunds |
| AOV | GMV divided by orders |
| Net revenue | 22% × (GMV − discount) + delivery fee |
| Contribution | Net revenue − rider − packaging − night store cost (refunds not deducted) |
| Store cost | ₹2,300 per night store per night, shared by that night's orders |
| Night repeat rate | Night customers with 2+ night orders, divided by all night customers |
| On time | Delivered within the promised minutes |
""")
elif view == "Data quality":
    for title, name in [("Issues and fixes", "issues"), ("Raw rows to delivered orders", "waterfall"),
                        ("City spellings", "city_labels"), ("What changes if a fix is skipped", "fix_impact")]:
        section(title)
        show(table(name))
elif view == "Verification":
    section("Checks run when the data was built")
    show(checks)
    if matched:
        section("Dashboard (pandas) against the SQL answers")
        show(match)
    else:
        st.info("Run run_pipeline.py and then run_dashboard_data.py to add the SQL comparison.")
