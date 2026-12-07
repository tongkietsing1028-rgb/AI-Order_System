from datetime import timedelta

import pandas as pd
import streamlit as st

import config
from core import sales, ui

ui.require_role(config.ROLE_ADMIN)  # must stay first

DEFAULT_DAYS = 30
MAX_DAYS = 366
REVENUE_COLOR = "#257de0"

st.title("📈 Sales History")
st.caption(
    "Each day's sales are the orders closed (\"Picked Up, Close Order\") that day. "
    "\"Revenue Today\" on the Home Page starts from zero every midnight; earlier days stay here."
)

today = config.now().date()
picked = st.date_input(
    "Date range",
    value=(today - timedelta(days=DEFAULT_DAYS - 1), today),
    max_value=today,
)
if not isinstance(picked, (tuple, list)) or len(picked) != 2:
    st.info("Pick an end date to see the history.")
    st.stop()
first, last = picked
if (last - first).days + 1 > MAX_DAYS:
    st.warning(f"Please pick a range of at most {MAX_DAYS} days.")
    st.stop()

orders = sales.completed_orders(first, last)
days = sales.daily_summary(orders, first, last)

# ---- Totals for the range ----
total_revenue = sum(d["revenue"] for d in days)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Revenue", f"RM{total_revenue:.2f}")
c2.metric("Orders", len(orders))
c3.metric("Items sold", sum(d["items_sold"] for d in days))
c4.metric("Avg revenue / day", f"RM{total_revenue / len(days):.2f}")

if not orders:
    st.info("No completed orders in this range.")
    st.stop()

# ---- Daily revenue chart (oldest on the left) ----
st.subheader("Daily revenue (RM)")
chart = pd.DataFrame(days[::-1]).set_index("date")[["revenue"]]
st.bar_chart(chart, y="revenue", y_label="RM", x_label="", color=REVENUE_COLOR)

# ---- Daily table ----
st.subheader("By day")
table = pd.DataFrame(days)
st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    column_config={
        "date": st.column_config.TextColumn("Date"),
        "orders": st.column_config.NumberColumn("Orders"),
        "items_sold": st.column_config.NumberColumn("Items sold"),
        "revenue": st.column_config.NumberColumn("Revenue (RM)", format="%.2f"),
    },
)
st.download_button(
    "⬇️ Download CSV",
    table.to_csv(index=False).encode("utf-8-sig"),  # BOM so Excel opens Chinese names correctly
    file_name=f"sales_{first:%Y%m%d}_{last:%Y%m%d}.csv",
    mime="text/csv",
)

# ---- One day's sales record ----
st.subheader("Day detail")
sale_days = [d["date"] for d in days if d["orders"]]
day = st.selectbox("Day", sale_days)
day_orders = [o for o in orders if o["completed_at"].startswith(day)]

st.markdown("**By product**")
st.dataframe(
    pd.DataFrame(sales.product_breakdown(day_orders)),
    hide_index=True,
    width="stretch",
    column_config={
        "product": st.column_config.TextColumn("Product"),
        "qty": st.column_config.NumberColumn("Qty"),
        "revenue": st.column_config.NumberColumn("Revenue (RM)", format="%.2f"),
    },
)

st.markdown("**Orders**")
st.dataframe(
    pd.DataFrame([
        {
            "id": f"#{o['id']}",
            "customer": o["customer_name"] or "Customer",
            "items": ", ".join(f"{i['name']} x{i['qty']}" for i in o["items"]),
            "total": o["total_price"],
            "completed": o["completed_at"][11:16],
        }
        for o in day_orders
    ]),
    hide_index=True,
    width="stretch",
    column_config={
        "id": st.column_config.TextColumn("Order"),
        "customer": st.column_config.TextColumn("Customer"),
        "items": st.column_config.TextColumn("Items"),
        "total": st.column_config.NumberColumn("Total (RM)", format="%.2f"),
        "completed": st.column_config.TextColumn("Closed at"),
    },
)
