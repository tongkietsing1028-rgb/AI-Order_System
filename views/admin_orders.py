import streamlit as st

import config
from core import db, notify, overdue, sales, ui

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

CANCELLED_BY_LABELS = {
    config.CANCELLED_BY_MERCHANT: "by shop",
    config.CANCELLED_BY_CUSTOMER: "by customer",
    config.CANCELLED_BY_AUTO: "auto, overdue",
}

REMINDERS = len(config.REMIND_AFTER_MINUTES)

# Live countdown that ticks every second in the browser (the board itself refreshes every 10 s)
COUNTDOWN_HTML = """
<div id="c" style="font-family:'Source Sans Pro',sans-serif;font-size:14px;font-weight:600;"></div>
<script>
const pickup = __PICKUP__, cancelAt = __CANCEL__;
const el = document.getElementById("c");
const pad = n => String(n).padStart(2, "0");
function fmt(ms) {
  const s = Math.max(0, Math.floor(ms / 1000));
  const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
  if (d) return d + "d " + h + "h";
  if (h) return h + "h " + pad(m) + "m";
  return pad(m) + ":" + pad(s % 60);
}
function tick() {
  const now = Date.now();
  if (now < pickup) {
    el.textContent = "⏱ Pickup in " + fmt(pickup - now);
    el.style.color = pickup - now < 15 * 60000 ? "#d28e05" : "#808495";
  } else if (cancelAt !== null) {
    el.textContent = now < cancelAt
      ? "⏰ Overdue " + fmt(now - pickup) + " · auto-cancel in " + fmt(cancelAt - now)
      : "⏰ Auto-cancelling…";
    el.style.color = "#ff4b4b";
  } else {
    el.textContent = "⏰ Customer late by " + fmt(now - pickup);
    el.style.color = "#d28e05";
  }
}
tick();
setInterval(tick, 1000);
</script>
"""


def label_of(status: str) -> str:
    return config.STATUS_LABELS.get(status, status)


def _changed_elsewhere(order_id: int) -> None:
    st.toast(f"Order #{order_id} was already changed (e.g. cancelled). The board has been refreshed.", icon="ℹ️")


def advance(order_id: int, current: str, new_status: str) -> None:
    if not db.update_order_status(order_id, new_status, expected=[current]):
        _changed_elsewhere(order_id)
        return
    if new_status == config.STATUS_READY:
        if notify.notify_order_ready(order_id):
            st.toast(f"Customer notified for order #{order_id}", icon="✅")
        else:
            st.toast(
                f"Notification failed for order #{order_id}. Please contact the customer.",
                icon="⚠️",
            )


def go_back(order_id: int, current: str, previous: str) -> None:
    if not db.update_order_status(order_id, previous, expected=[current]):
        _changed_elsewhere(order_id)


def cancel(order_id: int) -> None:
    if not db.update_order_status(
        order_id, config.STATUS_CANCELLED,
        expected=config.BOARD_STATUSES, cancelled_by=config.CANCELLED_BY_MERCHANT,
    ):
        _changed_elsewhere(order_id)
        return
    if st.session_state.get(f"notify_cancel_{order_id}", True):
        if notify.notify_order_cancelled(order_id):
            st.toast(f"Order #{order_id} cancelled and customer notified", icon="🗑️")
        else:
            st.toast(f"Order #{order_id} cancelled, but notification failed", icon="⚠️")
    else:
        st.toast(f"Order #{order_id} cancelled", icon="🗑️")


def countdown(order: dict) -> None:
    pickup = ui.parse_dt(order["pickup_time"])
    if pickup is None:
        return
    cancel_at = overdue.auto_cancel_time(order) if order["status"] in config.OVERDUE_STATUSES else None
    html = (
        COUNTDOWN_HTML
        .replace("__PICKUP__", str(int(pickup.timestamp() * 1000)))
        .replace("__CANCEL__", str(int(cancel_at.timestamp() * 1000)) if cancel_at else "null")
    )
    st.iframe(html, height=24)  # Only numbers we computed go into this HTML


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
        countdown(order)

        if overdue.is_overdue(order):
            sent = order["reminder_count"]
            cancel_at = overdue.auto_cancel_time(order)
            st.error(
                f"🔔 Overdue, reminder {max(sent, 1)}/{REMINDERS}. "
                f"Mark it Ready or cancel it; otherwise it's cancelled automatically at {cancel_at:%H:%M}."
            )
        else:
            pickup = ui.parse_dt(order["pickup_time"])
            if status == config.STATUS_READY and pickup is not None and config.now() > pickup:
                st.warning("Past pickup time: the customer hasn't collected it yet")

        next_status, label = NEXT_STEP[status]
        st.button(label, key=f"adv_{oid}", type="primary", on_click=advance, args=(oid, status, next_status))

        left, right = st.columns(2)
        if status in PREVIOUS_STEP:
            left.button(
                "↩ Go Back", key=f"back_{oid}",
                on_click=go_back, args=(oid, status, PREVIOUS_STEP[status]),
            )
        with right.popover("Cancel Order"):
            st.checkbox("Also notify customer", value=True, key=f"notify_cancel_{oid}")
            st.button("Confirm Cancel", key=f"cancel_{oid}", on_click=cancel, args=(oid,))


def toast_new_reminders(orders: list[dict]) -> None:
    """Pop up a notice the first time this page sees an order reach a new reminder."""
    seen = st.session_state.setdefault("_seen_reminders", {})
    first_load = not st.session_state.get("_board_loaded")
    for o in orders:
        sent = o["reminder_count"]
        if sent > seen.get(o["id"], 0) and not first_load:
            st.toast(f"Order #{o['id']} is overdue (reminder {sent}/{REMINDERS})", icon="🔔")
        seen[o["id"]] = sent
    st.session_state["_board_loaded"] = True


def stats(board_orders: list[dict], columns_ready: bool) -> None:
    overdue_now = [o for o in board_orders if overdue.is_overdue(o)]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overdue now", len(overdue_now))
    if columns_ready:
        start, end = sales.day_bounds(config.now().date(), config.now().date())
        by_customer = db.count_cancelled_between(start, end, config.CANCELLED_BY_CUSTOMER)
        by_auto = db.count_cancelled_between(start, end, config.CANCELLED_BY_AUTO)
        c2.metric("Cancelled today", by_customer + by_auto, help="Cancelled by customers + cancelled automatically. Cancels by the shop are not counted.")
        c3.metric("By customer (today)", by_customer)
        c4.metric("Auto-cancelled (today)", by_auto)
    if overdue_now:
        st.error(
            f"⏰ {len(overdue_now)} order(s) are past their pickup time and not ready. "
            f"They are cancelled automatically {config.AUTO_CANCEL_AFTER_MINUTES} minutes after pickup."
        )


@st.fragment(run_every=10)
def board(columns_ready: bool) -> None:
    groups = {
        status: sorted(  # Earliest pickup time first; orders without a pickup time go last
            db.list_orders(status=status),
            key=lambda o: o["pickup_time"] or "9999",
        )
        for status in config.BOARD_STATUSES
    }
    all_orders = [o for g in groups.values() for o in g]
    toast_new_reminders(all_orders)
    stats(all_orders, columns_ready)

    columns = st.columns(len(config.BOARD_STATUSES))
    for column, status in zip(columns, config.BOARD_STATUSES):
        group = groups[status]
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
            label = label_of(order["status"])
            if order["status"] == config.STATUS_CANCELLED and order["cancelled_by"]:
                label += f", {CANCELLED_BY_LABELS.get(order['cancelled_by'], order['cancelled_by'])}"
            st.text(
                f"#{order['id']} [{label}] "
                f"RM {(order['total_price'] or 0):.2f}  {items}"
            )


st.title("📋 Order Board")
st.caption(
    'Auto-refreshes every 10 seconds. "Ready, Notify Customer" sends a message to the '
    "customer's chat page automatically. After pickup, click \"Close Order\" to count it in revenue. "
    f"Orders not ready by their pickup time trigger {REMINDERS} reminders "
    f"(the customer is told each time) and are cancelled automatically "
    f"{config.AUTO_CANCEL_AFTER_MINUTES} minutes after pickup."
)

columns_ready = db.overdue_columns_ready()
if not columns_ready:
    st.error(
        "Overdue reminders, auto-cancel and the cancel counter need new database columns. "
        "Open Supabase → SQL Editor, paste all of supabase/schema.sql and run it, then refresh."
    )

handoffs = db.list_handoffs()
if handoffs:
    st.warning(f"Customers needing human assistance: {len(handoffs)}")

board(columns_ready)
