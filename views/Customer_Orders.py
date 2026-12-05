import streamlit as st 

import config 
from core import db, ui 

me = ui.require_role(config.ROLE_CUSTOMER) 
customer_id = me["id"]

st.title("📄 My Orders")
