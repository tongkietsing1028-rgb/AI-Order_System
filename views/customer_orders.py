import streamlit as st 

import config 
from core import db, notify, order_flow, ui

me = ui.require_role(config.ROLE_CUSTOMER)
customer_id = me["id"]

STEPS = [config.STATUS_PENDING, config.STATUS_PREPARING, config.STATUS_READY, config.STATUS_DONE]

CANCEL_MESSAGES = {
    config.CANCELLED_BY_MERCHANT: "This order was cancelled by the shop.",
    config.CANCELLED_BY_CUSTOMER: "You cancelled this order.",
    config.CANCELLED_BY_AUTO: "Sorry, this order was cancelled automatically because it couldn't be ready in time.",
}

st.title("📄 My Orders")
st.caption("Auto renew every 10 seconds")

@st.fragment(run_every = 10)
def orders_view() -> None: 
    orders = db.list_orders(customer_id=customer_id, limit = 30) 

    if not orders: 
        st.info ("You don't have any orders yet. Go to shop staff tell the staff what you want")
        return

    for o in orders: 
        with st.container(border = True): 
            st.markdown(f"**Order #{o['id']}** Rm{o['total_price']:.2f}")
            for item in o["items"]: 
                st.text(f"{item['name']} x{item['qty']}")
            st.caption(f"Pick up time: {ui.fmt_dt(o['pickup_time'])}")
            
            status = o["status"]
            if status == config.STATUS_CANCELLED:
                st.error(CANCEL_MESSAGES.get(o["cancelled_by"], "This order has been cancelled."))
            elif status == config.STATUS_READY:
                st.success("Done, come and pick up your order! ")
            elif status == config.STATUS_DONE:
                st.caption("Done, Thanks for your order")
            else:
                step = STEPS.index(status)
                st.progress((step + 1) / len(STEPS), text = f"Progress: {config.STATUS_LABELS[status]}")
                if status == config.STATUS_PENDING:
                    with st.popover("Cancel order"):
                        st.write(f"Cancel order #{o['id']}? This can't be undone.")
                        st.button(
                            "Confirm cancel", key=f"cancel_{o['id']}", type="primary",
                            on_click=cancel_order, args=(o["id"],),
                        )


def cancel_order(order_id: int) -> None:
    result = order_flow.cancel_by_customer(customer_id, order_id)
    if result == "cancelled":
        notify.notify_customer_cancelled(order_id)  # Keep the chat in step with the order
        st.toast(f"Order #{order_id} cancelled", icon="🗑️")
    elif result == "too_late":
        st.toast(f"Order #{order_id} is already being prepared and can't be cancelled here. Please ask the shop in chat.", icon="⚠️")
    else:
        st.toast("Order not found", icon="⚠️")


orders_view()