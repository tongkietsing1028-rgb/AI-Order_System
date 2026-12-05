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
                