import streamlit as st

import config
from core import db, notify, ui

ui.require_role(config.ROLE_ADMIN)  # must stay first

# current status -> (next status, button label)
NEXT_STEP = {
    config.STATUS_PENDING: (config.STATUS_PREPARING, "▶ Start Preparing"),
    config.STATUS_PREPARING: (config.STATUS_READY, "✅ Ready, Notify Customer"),
    config.STATUS_READY: (config.STATUS_DONE, "📦 Picked Up, Close Order"),
}

# current status -> previous status
PREVIOUS_STEP = {
    config.STATUS_PREPARING: config.STATUS_PENDING,
    config.STATUS_READY: config.STATUS_PREPARING,
}


def label_of(status: str) -> str:
    return config.STATUS_LABELS.get(status, status)


def advance(order_id: int, new_status: str) -> None:
    db.update_order_status(order_id, new_status)
    if new_status == config.STATUS_READY:
        if notify.notify_order_ready(order_id):
            st.toast(f"Customer notified for order #{order_id}", icon="✅")
        else:
            st.toast(
                f"Notification failed for order #{order_id}. Please contact the customer.",
                icon="⚠️",
            )


def go_back(order_id: int, previous: str) -> None:
    db.update_order_status(order_id, previous)


def cancel(order_id: int) -> None:
    db.update_order_status(order_id, config.STATUS_CANCELLED)
    if st.session_state.get(f"notify_cancel_{order_id}", True):
        if notify.notify_order_cancelled(order_id):
            st.toast(f"Order #{order_id} cancelled and customer notified", icon="🗑️")
        else:
            st.toast(f"Order #{order_id} cancelled, but notification failed", icon="⚠️")
    else:
        st.toast(f"Order #{order_id} cancelled", icon="🗑️")


def render_card(order: dict) -> None:
    oid = order["id"]
    status = order["status"]
    with st.container(border=True):
        st.markdown(f"**#{oid}** {order['customer_name'] or 'Customer'}")
        for item in order["items"]:
            note = f" ({item['note']})" if item.get("note") else ""
            st.text(f"{item['name']} x {item['qty']}{note}")
        st.caption(
            f"RM {(order['total_price'] or 0):.2f} | "
            f"Pickup {ui.fmt_dt(order['pickup_time'])}"
        )

        pickup = ui.parse_dt(order["pickup_time"])
        if pickup is not None and status != config.STATUS_READY and config.now() > pickup:
            st.error("⚠️ Past pickup time")

        next_status, label = NEXT_STEP[status]
        st.button(label, key=f"adv_{oid}", type="primary", on_click=advance, args=(oid, next_status))

        left, right = st.columns(2)
        if status in PREVIOUS_STEP:
            left.button(
                "↩ Go Back", key=f"back_{oid}",
                on_click=go_back, args=(oid, PREVIOUS_STEP[status]),
            )
        with right.popover("Cancel Order"):
            st.checkbox("Also notify customer", value=True, key=f"notify_cancel_{oid}")
            st.button("Confirm Cancel", key=f"cancel_{oid}", on_click=cancel, args=(oid,))


@st.fragment(run_every=10)
def board() -> None:
    columns = st.columns(len(config.BOARD_STATUSES))
    for column, status in zip(columns, config.BOARD_STATUSES):
        # Earliest pickup time first; orders without a pickup time go last
        group = sorted(
            db.list_orders(status=status),
            key=lambda o: o["pickup_time"] or "9999",
        )
        with column:
            st.subheader(f"{label_of(status)} ({len(group)})")
            if not group:
                st.caption("(No orders)")
            for order in group:
                render_card(order)

    closed_orders = sorted(
        db.list_orders(status=config.STATUS_DONE, limit=15)
        + db.list_orders(status=config.STATUS_CANCELLED, limit=15),
        key=lambda o: -o["id"],
    )[:15]
    with st.expander(f"Recently Completed / Cancelled ({len(closed_orders)})"):
        if not closed_orders:
            st.caption("(No orders)")
        for order in closed_orders:
            items = ", ".join(f"{i['name']} x {i['qty']}" for i in order["items"])
            st.text(
                f"#{order['id']} [{label_of(order['status'])}] "
                f"RM {(order['total_price'] or 0):.2f}  {items}"
            )


st.title("📋 Order Board")
st.caption(
    'Auto-refreshes every 10 seconds. "Ready, Notify Customer" sends a message to the '
    "customer's chat page automatically. After pickup, click \"Close Order\" to count it in revenue."
)

handoffs = db.list_handoffs()
if handoffs:
    st.warning(f"Customers needing human assistance: {len(handoffs)}")

board()