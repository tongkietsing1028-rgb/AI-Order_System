import streamlit as st 

import config 
from core import db, ui 

me = ui.require_role(config.ROLE_CUSTOMER) 
customer_id = me["id"]

st.title("📄 My Orders")

orders = db.list_orders(customer_id=customer_id, limit = 30) 

if not orders: 
    st.info ("You don't have any orders yet. Go to shop staff tell the staff what you want")
    st.stop()

for o in orders: 
    with st.container(border = True): 
        st.markdown(f"**Order #{o['id']}** Rm{o['total_price']:.2f}")
        for item in o["items"]: 
            st.text(f"{item['name']} x{item['qty']}")
        st.captain(f"Pick up time: {ui.fmt_dt(o['pickup_time'])}")