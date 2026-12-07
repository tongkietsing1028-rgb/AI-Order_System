"""Sales history: daily totals computed from completed orders.

Nothing is stored separately or reset by a scheduled job. A sale belongs to the day its order
was completed, so "today" automatically starts from zero at midnight (UTC+8) and every earlier
day stays in the history.
"""
from collections import defaultdict
from datetime import date, timedelta

import config
from core import db


def day_bounds(first: date, last: date) -> tuple[str, str]:
    """[first 00:00, day after last 00:00) as local time strings."""
    return f"{first:%Y-%m-%d} 00:00", f"{last + timedelta(days=1):%Y-%m-%d} 00:00"


def completed_orders(first: date, last: date) -> list[dict]:
    """Completed orders from day `first` to day `last`, both inclusive."""
    return db.list_completed_between(*day_bounds(first, last))


def today_orders() -> list[dict]:
    today = config.now().date()
    return completed_orders(today, today)


def daily_summary(orders: list[dict], first: date, last: date) -> list[dict]:
    """One row per day from `first` to `last` (days with no sales included, newest first)."""
    by_day: dict[str, list[dict]] = defaultdict(list)
    for o in orders:
        by_day[o["completed_at"][:10]].append(o)

    rows = []
    day = last
    while day >= first:
        key = f"{day:%Y-%m-%d}"
        group = by_day.get(key, [])
        revenue = round(sum(o["total_price"] or 0 for o in group), 2)
        rows.append({
            "date": key,
            "orders": len(group),
            "items_sold": sum(i["qty"] for o in group for i in o["items"]),
            "revenue": revenue,
        })
        day -= timedelta(days=1)
    return rows


def product_breakdown(orders: list[dict]) -> list[dict]:
    """Quantity sold and revenue per product, best seller (by revenue) first.
    Uses the name and price stored on each order, so deleted or renamed products still show correctly."""
    totals: dict[str, dict] = {}
    for o in orders:
        for i in o["items"]:
            row = totals.setdefault(i["name"], {"product": i["name"], "qty": 0, "revenue": 0.0})
            row["qty"] += i["qty"]
            row["revenue"] += i["price"] * i["qty"]
    rows = sorted(totals.values(), key=lambda r: (-r["revenue"], r["product"]))
    for r in rows:
        r["revenue"] = round(r["revenue"], 2)
    return rows
