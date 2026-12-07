import streamlit as st

import config
from core import db, order_flow, ui

# Customer id always comes from the logged-in identity, never from user input
me = ui.require_role(config.ROLE_CUSTOMER)
customer_id = me["id"]
customer_name = me["display_name"] or me["email"].split("@")[0]

st.title("💬 Order Chat")
st.caption(
    "Just tell the staff what you'd like, e.g. \"Two mango cakes, pick up tomorrow at 3 PM.\" "
    "You'll be notified here once your order is ready."
)

if not (config.ILMU_API_KEY and config.ILMU_BASE_URL and config.ILMU_MODEL):
    st.warning("The shop assistant is temporarily unavailable (AI setup is not complete).")

with st.sidebar.expander("📋 Today's Menu", expanded=False):
    menu = db.list_products(only_available=True)
    if not menu:
        st.caption("No products available")
    for p in menu:
        st.text(f"{p['name']}  RM {p['price']:.2f}")


def clear_history() -> None:
    order_flow.reset_conversation(customer_id)
    ui.flash("Chat history cleared", "success")


with st.sidebar.popover("🗑️ Clear chat history"):
    st.write(
        "Delete all messages in this chat? Any order you haven't confirmed yet will also be discarded. "
        "Placed orders are not affected."
    )
    st.button("Confirm clear", type="primary", on_click=clear_history)


@st.fragment(run_every=4)
def history() -> None:
    """Refresh the chat every 4 seconds so 'order ready' notices appear on their own."""
    messages = db.get_recent_messages(customer_id, 100)
    if not messages:
        st.info('Say something to start, e.g. "Two mango cakes, pick up tomorrow at 3 PM."')
    for m in messages:
        with st.chat_message("user" if m["role"] == "user" else "assistant"):
            st.markdown(m["content"].replace("\n", "  \n"))


history()

prompt = st.chat_input("Type a message...")
if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.spinner("Staff is typing..."):
        order_flow.handle_message(customer_id, prompt, customer_name)
    st.rerun()