import pandas as pd
import streamlit as st

import config 
from core import db, product_admin, ui

ui.require_role(config.ROLE_CUSTOMER)
customer_id = me["id"]

st.titile("Order Chat")
st.caption("Just tell the staff what you want, for example: I'd like two mango cakes, to pick up tomorrow at 3 PM. Once the staff has finished making it, you'll be notified here.")

customer_name = me["display name"] or me["email"].split("@")[0]

if not (config.ILMU_API_KEY and config.ILMU_BASE_URL and config.ILMU_MODEL):
    st.writing("The shop assistant is temporarily unavailable (the site has not finished setting up the AI)")

with st.sidebar: 
    with st.expander("Today's Menu", expanded = False): 
        products = db.list_products(active_only=True)

        if not products: 
            st.caption("No products available")
        else: 
            for p in products: 
                st.text(f"{p['name']} RM{p['price']:.2f}")

@st.fragment(run_every = 4)
def history() -> None: 
    messages = db.get_recent_messages(customer_id, 100)

    if not messages: 
        st.info("Say something to start, exp: I'd l.ike two mango cakes to pick up at tomorrow 3PM")

        for m in messages: 
            with st.chat_message("user" if m["role"] == "user" else "assistant"): 
                st.markdown(m["content"].replace("\n", "\n"))
history()

prompt = st.chat_input("Type a message...")
if prompt: 
    with st.chat_message("user"): 
        with st.chat_message("user"): 
            st.markdown(prompt)
        with st.spinner("Staff is typing..."): 
            order_flow.handle_message(customer_id, prompt, customer_name)
        st.rerun()