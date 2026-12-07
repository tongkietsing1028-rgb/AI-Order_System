import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv



# Project Configuration

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")



# AI Configuration (ILMU)

ILMU_API_KEY = os.getenv("ILMU_API_KEY", "")
ILMU_BASE_URL = os.getenv("ILMU_BASE_URL", "")
ILMU_MODEL = os.getenv("ILMU_MODEL", "")



# Supabase Configuration


SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "").strip()
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "").strip()



# Admin Configuration
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin").strip().lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "123456789")
LOCAL_ADMIN_ID = "local-admin"

ROLE_ADMIN = "admin"
ROLE_CUSTOMER = "customer"


TZ = timezone(timedelta(hours=8))
TIME_FMT = "%Y-%m-%d %H:%M:%S"


def now() -> datetime:
    return datetime.now(TZ)


def now_str() -> str:
    return now().strftime(TIME_FMT)



# Order Status Constants
STATUS_PENDING = "pending"
STATUS_PREPARING = "preparing"
STATUS_READY = "ready"
STATUS_DONE = "completed"
STATUS_CANCELLED = "cancelled"

ALL_STATUSES = [
    STATUS_PENDING,
    STATUS_PREPARING,
    STATUS_READY,
    STATUS_DONE,
    STATUS_CANCELLED,
]

# Active order statuses displayed on the dashboard, in workflow order.
BOARD_STATUSES = [
    STATUS_PENDING,
    STATUS_PREPARING,
    STATUS_READY,
]


# Overdue handling: an order is overdue when its pickup time has passed but it isn't ready yet.
# The merchant is reminded (and the customer told) at each of these minutes after the pickup time,
# then the order is cancelled automatically.
OVERDUE_STATUSES = [STATUS_PENDING, STATUS_PREPARING]
REMIND_AFTER_MINUTES = [0, 10]
AUTO_CANCEL_AFTER_MINUTES = 20
OVERDUE_CHECK_SECONDS = 30

# Who cancelled an order
CANCELLED_BY_MERCHANT = "merchant"
CANCELLED_BY_CUSTOMER = "customer"
CANCELLED_BY_AUTO = "auto"


# Order Status Display Labels
# User-facing labels for order statuses.
STATUS_LABELS = {
    STATUS_PENDING: "Pending",
    STATUS_PREPARING: "Preparing",
    STATUS_READY: "Ready for Pickup",
    STATUS_DONE: "Completed",
    STATUS_CANCELLED: "Cancelled",
}



# Conversation Draft States
DRAFT_IDLE = "idle"
DRAFT_COLLECTING = "collecting"
DRAFT_CONFIRMING = "confirming"



# Valid AI Intent Values
INTENTS = [
    "order",
    "ask_menu",
    "confirm",
    "cancel",
    "human",
    "other",
    "unknown",
]
