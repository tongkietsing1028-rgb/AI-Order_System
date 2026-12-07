import streamlit as st

import config
from core import ui

profile = ui.start()

if profile["role"] == config.ROLE_ADMIN:
    pages = [
        st.Page("views/admin_home.py", title="Home Page", icon="🛍️", default=True),
        st.Page("views/admin_products.py", title="Product Management", icon="📦"),
        st.Page("views/admin_orders.py", title="Order Board", icon="📋"),
        st.Page("views/admin_history.py", title="Sales History", icon="📈"),
    ]
else:
    pages = [
        st.Page("views/customer_chat.py", title="Order Chat", icon="💬", default=True),
        st.Page("views/customer_orders.py", title="My Order", icon="🧾"),
    ]

st.navigation(pages).run()