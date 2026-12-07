"""Overdue orders: remind the merchant, tell the customer, and cancel automatically.

An order is overdue when its pickup time has passed while it is still Pending or Preparing.
- At each minute in config.REMIND_AFTER_MINUTES after pickup, the merchant is reminded (Order Board)
  and the customer is told the shop has been reminded.
- After all reminders, at config.AUTO_CANCEL_AFTER_MINUTES after pickup, the order is cancelled
  automatically and the customer gets an apology.

A background thread runs check_once() every config.OVERDUE_CHECK_SECONDS, so this works even when
nobody has the Order Board open. Every change is conditional in the database, so several app processes
(or a merchant clicking at the same moment) never send a reminder twice or revive a cancelled order.
"""
import logging
import threading
import time
from datetime import datetime, timedelta

import config
from core import db, notify

log = logging.getLogger(__name__)


def _parse(text: str | None) -> datetime | None:
    if not text:
        return None
    return datetime.strptime(text[:16], "%Y-%m-%d %H:%M").replace(tzinfo=config.TZ)


def auto_cancel_time(order: dict) -> datetime | None:
    pickup = _parse(order.get("pickup_time"))
    return pickup + timedelta(minutes=config.AUTO_CANCEL_AFTER_MINUTES) if pickup else None


def reminders_due(order: dict, now: datetime) -> int:
    """How many reminders should have been sent by `now`."""
    pickup = _parse(order.get("pickup_time"))
    if pickup is None or order["status"] not in config.OVERDUE_STATUSES:
        return 0
    return sum(now >= pickup + timedelta(minutes=m) for m in config.REMIND_AFTER_MINUTES)


def is_overdue(order: dict, now: datetime | None = None) -> bool:
    return reminders_due(order, now or config.now()) > 0


def check_once(now: datetime | None = None) -> list[str]:
    """Send due reminders and auto-cancel orders past the limit. Returns what was done (for logs and tests).
    At most one step per order per check, so a long outage doesn't send everything at once."""
    now = now or config.now()
    actions: list[str] = []
    for order in db.list_overdue_candidates():
        oid = order["id"]
        sent = order["reminder_count"]
        cancel_at = auto_cancel_time(order)

        if sent >= len(config.REMIND_AFTER_MINUTES) and cancel_at and now >= cancel_at:
            if db.update_order_status(
                oid, config.STATUS_CANCELLED,
                expected=config.OVERDUE_STATUSES, cancelled_by=config.CANCELLED_BY_AUTO,
            ):
                notify.notify_order_auto_cancelled(oid)
                actions.append(f"auto_cancelled #{oid}")
            continue

        if sent < reminders_due(order, now) and db.record_reminder(oid, sent):
            notify.notify_order_delayed(oid, cancel_at.strftime("%H:%M") if cancel_at else None)
            actions.append(f"reminder {sent + 1} #{oid}")
    return actions


# ---- Background thread ----
_started = False
_start_guard = threading.Lock()


def _loop() -> None:
    warned = False
    while True:
        try:
            if db.overdue_columns_ready():
                for action in check_once():
                    log.info("Overdue check: %s", action)
            elif not warned:
                log.warning("Overdue checks are off: re-run supabase/schema.sql to add the new order columns")
                warned = True
        except Exception:  # noqa: BLE001  Never let the checker thread die
            log.exception("Overdue check failed")
        time.sleep(config.OVERDUE_CHECK_SECONDS)


def start_background_checker() -> None:
    """Start the checker once per app process. Safe to call on every page load."""
    global _started
    with _start_guard:
        if _started:
            return
        _started = True
    threading.Thread(target=_loop, name="overdue-checker", daemon=True).start()
