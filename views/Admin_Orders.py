import streamlit as st

import config
from core import db, notify, ui

# Step 1: page header
ui.require_role(config.ROLE_ADMIN)

st.title("📋 Order Board")
st.caption(
    '"Ready, Notify Customer" sends a message to the customer automatically. '
    'After pickup, click "Close Order" to count it in revenue.'
)


# Step 3: order card
def render_card(order: dict) -> None:
    oid = order["id"]
    with st.container(border=True):
        st.markdown(f"**#{oid}** {order['customer_name'] or 'Customer'}")
        for item in order["items"]:
            note = f" ({item['note']})" if item.get("note") else ""
            st.text(f"{item['name']} ×{item['qty']}{note}")
        st.caption(f"RM {order['total_price']:.2f} | Pickup {ui.fmt_dt(order['pickup_time'])}")


# Step 2: three columns by status
columns = st.columns(len(config.BOARD_STATUSES))
for column, status in zip(columns, config.BOARD_STATUSES):
    # Step 4: earliest pickup first, orders without a time go last
    group = sorted(db.list_orders(status=status), key=lambda o: o["pickup_time"] or "9999")
    with column:
        st.subheader(f"{status} ({len(group)})")
        if not group:
            st.caption("(No orders)")
        for order in group:
            render_card(order)