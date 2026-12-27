import streamlit as st

import ask
from ui import load_orders, page_header

page_header("Ask the data", "Plain-English questions about delivered orders. All data, filters do not apply.")
st.caption("This is a rule-based assistant, not a language model. It uses the dashboard's own calculations "
           "and refuses any question it does not fully understand.")

picked = st.pills("Examples", ask.EXAMPLES, key="ask_example")
typed = st.text_input("Your question", placeholder="e.g. Which city has the worst night margin?")
question = typed.strip() or picked

if question:
    st.markdown(f"**{question}**")
    reply = ask.answer(question, load_orders())
    (st.success if reply.ok else st.warning)(reply.text)
    if reply.table is not None:
        st.dataframe(reply.table, hide_index=True, width="stretch")
    if reply.how:
        st.caption(f"How this was computed: {reply.how}")
