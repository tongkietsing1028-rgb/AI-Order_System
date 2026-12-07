# 🛍️ OrderFlow AI

**An AI customer-service assistant that takes orders for small businesses, so no order gets missed.**

Customers order by chatting in plain English, Bahasa Melayu or Chinese. The AI collects the order, confirms it, and sends it to one merchant board. From that board the shop moves each order from *Pending* to *Completed*. The system reminds the shop about late orders, keeps customers updated in their chat, and calculates sales automatically.

---

## Table of contents

- [The problem](#the-problem)
- [The solution](#the-solution)
- [How it works](#how-it-works)
- [Features](#features)
  - [Customer side](#customer-side)
  - [AI ordering assistant](#ai-ordering-assistant)
  - [Merchant side](#merchant-side)
  - [Automation](#automation)
  - [Reliability and security](#reliability-and-security)
- [Order lifecycle](#order-lifecycle)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Database](#database)
- [Getting started](#getting-started)
- [Signing in](#signing-in)
- [Configuration](#configuration)
- [Deployment (Streamlit Community Cloud)](#deployment-streamlit-community-cloud)
- [Troubleshooting](#troubleshooting)

---

## The problem

Many small merchants (home bakers, cafés, food stalls) take orders through WhatsApp. That works at first, but as the shop gets busy:

- **Orders get missed.** Messages get buried in a flood of chats.
- **Orders are hard to track.** Nobody knows which orders are pending, being prepared, or ready for pickup.
- **Nobody has time to reply.** The owner is busy making the product, and customers wait or leave.
- **Late orders slip through.** Nobody notices an order that won't be ready by its pickup time until the customer arrives.
- **Sales are unclear.** Totals are added up by hand at the end of the day.

## The solution

OrderFlow AI gives the **customer-service role to an AI** and gives the merchant **one place to run every order**:

1. **The AI chats with customers** in natural language. It answers menu questions and collects the items, quantities and pickup time.
2. **The AI confirms the order** with the customer before placing it, so mistakes are caught early. When it can't understand the customer, it hands them over to the merchant.
3. **Every order lands on one Order Board**, where the merchant tracks it through *Pending → Preparing → Ready → Completed*.
4. **Customers are kept updated automatically.** They get a message in their chat when an order is ready, delayed or cancelled.
5. **Overdue orders are handled automatically.** The merchant is reminded, the customer is told, and the order is cancelled if it is still not ready.
6. **Sales are calculated automatically**, both for today and as a day-by-day history with CSV export.

All data (users, products, orders, chat history) is stored in **Supabase**.

---

## How it works

```mermaid
flowchart LR
    C[Customer] -- chats --> AI[AI assistant]
    AI -- parse message to JSON --> F[Order flow logic]
    F -- check menu, prices, prep time --> DB[(Supabase)]
    F -- reply / confirm --> C
    F -- confirmed order --> DB
    DB --> B[Merchant Order Board]
    B -- Ready / Cancel --> N[Notifications]
    N -- message in chat --> C
    O[Overdue checker] -- reminders / auto-cancel --> DB
    DB --> S[Dashboard & Sales History]
```

The AI is used for two narrow jobs only:

1. **Understanding:** it turns a customer message into structured JSON (intent, items, quantities, pickup time).
2. **Replying:** it writes a friendly reply in the customer's language from **facts the program supplies**.

Everything in between is plain, deterministic Python: product matching, prices, totals, prep-time checks and order creation. This means the AI **cannot invent prices, products or order numbers**.

---

## Features

### Customer side

| Feature | Description |
|---|---|
| **Sign up / sign in** | Email and password accounts through Supabase Auth. |
| **💬 Order Chat** | Order by chatting with the AI, just like messaging the shop on WhatsApp. |
| **Today's Menu** | A sidebar list of every available product and its price. |
| **Live notifications** | The chat refreshes every 4 seconds, so "your order is ready", "delayed" or "cancelled" messages appear without reloading the page. |
| **Clear chat history** | Start the conversation over. This discards an unconfirmed draft, but orders already placed are not affected. |
| **🧾 My Orders** | Every order with its items, total, pickup time and a progress bar (Pending → Preparing → Ready → Completed). Refreshes every 10 seconds. |
| **Cancel an order** | A customer can cancel an order themselves while it is still *Pending*, either on My Orders or by saying so in the chat. After that, the merchant decides. |
| **Clear cancel reasons** | A cancelled order says whether the shop cancelled it, the customer cancelled it, or it was cancelled automatically because it couldn't be ready in time. |

### AI ordering assistant

| Feature | Description |
|---|---|
| **Multilingual** | Understands and replies in English, Bahasa Melayu and Chinese, matching the customer's latest message. |
| **Natural ordering** | Understands messages such as *"Dua kek mangga, satu latte, ambil esok pukul 3"* or *"two mango cakes, pick up 5pm"*. |
| **Fuzzy product matching** | Handles typos, abbreviations, aliases and other languages (RapidFuzz plus the AI's English translation, e.g. *kek mangga → Mango Cake*). |
| **Asks for what's missing** | Asks one question at a time for a missing quantity or pickup time. It never guesses a quantity. |
| **Ambiguity handling** | If "coffee" could mean Latte or Americano, it asks the customer to choose. |
| **Edit while ordering** | Customers can add, change or remove items mid-conversation; the AI keeps the full draft up to date. |
| **Relative pickup times** | Understands "3pm", "tomorrow 9am" and similar, and asks for an exact time when the customer only says "tomorrow morning". |
| **Prep-time check** | If the requested pickup is earlier than the products can be made, the AI offers the earliest possible time. Replying "OK" accepts it. |
| **Sold-out awareness** | Tells the customer when an item is unavailable and lists what is available, including items taken off sale mid-conversation. |
| **Menu questions** | Answers "what do you have?" with the current menu and prices. |
| **Confirm before placing** | Shows an order summary with prices, total and pickup time, and only places the order after the customer confirms. |
| **Human handoff** | Hands the customer over to the merchant if they ask for a human, if the AI fails to understand them twice in a row, or if they want to cancel an order that is already being prepared. |
| **Prompt-injection safe** | Customer text is treated only as data to parse, never as instructions. |

### Merchant side

**🛍️ Home Page (Dashboard)**
- The number of orders in each status (Pending / Preparing / Ready for Pickup).
- **Completed Today** and **Revenue Today**, which reset to zero at midnight (UTC+8).
- An alert for customers who need manual help.
- System status: whether the AI is configured and the database is connected.

**📋 Order Board**
- A Kanban board with three columns (*Pending*, *Preparing*, *Ready for Pickup*), sorted by earliest pickup time and refreshed every 10 seconds.
- One-click actions: **▶ Start Preparing → ✅ Ready, Notify Customer → 📦 Picked Up, Close Order**, plus **↩ Go Back** to undo a step.
- **Cancel Order**, with an option to notify the customer.
- A **live countdown** on every card that ticks every second: time until pickup, then how long the order is overdue and when it will be auto-cancelled.
- **Overdue alerts:** a red banner on late orders, a toast notification for every new reminder, and a warning when a ready order hasn't been collected.
- **Today's counters:** orders overdue now, cancelled today, cancelled by customers, and auto-cancelled.
- A **Recently Completed / Cancelled** list that shows who cancelled each order.
- A banner for customers needing human assistance.

**📦 Product Management**
- An editable table for the product name, aliases, price, minimum prep time and availability.
- **Available** toggle: untick it to make the AI tell customers the item is sold out.
- **Aliases** (English, Malay or Chinese names, e.g. *mango cake, kek mangga*) so the AI recognises how customers name things.
- **Min prep time**, used to calculate the earliest possible pickup.
- Add new products with a validated form; bulk delete products with a confirmation dialog. Past orders keep their original product names and prices.

**📈 Sales History**
- Pick any date range (up to 366 days; the default is the last 30).
- Totals for the range: revenue, orders, items sold and average revenue per day.
- A **daily revenue bar chart** and a day-by-day table.
- **⬇️ Download CSV** (opens correctly in Excel, including Chinese product names).
- **Day detail:** sales by product and every order closed that day.

### Automation

| Feature | Description |
|---|---|
| **Order-ready notification** | Clicking *Ready, Notify Customer* sends a message straight to the customer's chat. |
| **Overdue reminders** | When an order is still Pending or Preparing at its pickup time, the merchant is reminded at **0 and 10 minutes** after pickup, and the customer is told the shop has been reminded. |
| **Auto-cancel** | If the order is still not ready **20 minutes** after pickup, it is cancelled automatically and the customer receives an apology. |
| **Background checker** | A background thread checks every 30 seconds, so reminders and auto-cancels happen even when nobody has the Order Board open. |
| **Daily sales roll-over** | Each sale belongs to the day its order was closed, so "today" starts at zero at midnight and earlier days stay in the history. No scheduled job is needed. |

### Reliability and security

- **Prices come from the database, never from the AI.** Totals are always recalculated from current prices.
- **Safe concurrent updates:** every status change is conditional (e.g. "only if still Pending"). A merchant click, a customer cancel and the auto-cancel can never conflict or revive a cancelled order, and a reminder is never sent twice.
- **Per-customer locking**, so two messages sent quickly can't create duplicate orders.
- **Role-based access:** every page checks the signed-in role, and customers only ever see their own orders.
- **Graceful errors:** the chat handler never crashes the page, and the app shows clear setup messages when configuration or database columns are missing.

---

## Order lifecycle

```mermaid
stateDiagram-v2
    [*] --> Pending: customer confirms in chat
    Pending --> Preparing: Start Preparing
    Preparing --> Ready: Ready, Notify Customer
    Ready --> Completed: Picked Up, Close Order
    Preparing --> Pending: Go Back
    Ready --> Preparing: Go Back
    Pending --> Cancelled: customer / shop / auto (overdue)
    Preparing --> Cancelled: shop / auto (overdue)
    Ready --> Cancelled: shop
    Completed --> [*]
    Cancelled --> [*]
```

Only **Completed** orders count towards revenue.

---

## Tech stack

| Part | Technology |
|---|---|
| Web app | [Streamlit](https://streamlit.io) |
| Database & auth | [Supabase](https://supabase.com) (Postgres + Auth) |
| AI | OpenAI-compatible API (ILMU) through the `openai` SDK |
| Product matching | [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz) |
| Data & charts | pandas, Streamlit charts |
| Package manager | [uv](https://docs.astral.sh/uv/) |

---

## Project structure

```
app.py                  Entry point: sign-in and role-based navigation
config.py               Settings, status constants, overdue timings, timezone (UTC+8)
core/
  ai.py                 LLM client, JSON parsing and cleanup
  prompt.py             Prompt templates (message parsing and reply writing)
  matcher.py            Fuzzy product matching
  order_flow.py         Conversation, draft and order logic
  notify.py             Ready / delayed / cancelled notifications to the customer chat
  overdue.py            Overdue reminders, auto-cancel and the background checker
  sales.py              Daily sales totals and per-product breakdown
  product_admin.py      Product edit and add validation
  auth.py               Supabase sign-in / sign-up
  db.py                 Database access
  ui.py                 Shared UI: login screen, session, role checks, date formatting
views/
  admin_home.py         🛍️ Home Page (dashboard)
  admin_orders.py       📋 Order Board
  admin_products.py     📦 Product Management
  admin_history.py      📈 Sales History
  customer_chat.py      💬 Order Chat
  customer_orders.py    🧾 My Orders
supabase/schema.sql     Database schema (safe to re-run)
```

---

## Database

| Table | Purpose |
|---|---|
| `profiles` | Each user's display name and role (`admin` / `customer`) |
| `products` | Menu: name, aliases, price, minimum prep time, availability |
| `orders` | Order header: customer, status, total, pickup time, completed / cancelled time, who cancelled it, reminder count |
| `order_items` | Line items, storing the name and price **at order time**, so later price changes don't change old reports |
| `messages` | Chat history (customer, AI and merchant messages) |
| `drafts` | Each customer's order in progress before it is confirmed |
| `handoffs` | Customers waiting for manual help |

---

## Getting started

**Requirements:** Python 3.14+, [uv](https://docs.astral.sh/uv/), a [Supabase](https://supabase.com) project, and an ILMU (OpenAI-compatible) API key.

**1. Install**
```bash
uv sync
```

**2. Configure:** copy `.env.example` to `.env` and fill it in (see [Configuration](#configuration)).

**3. Create the database:** in Supabase, open **SQL Editor → New query**, paste all of `supabase/schema.sql` and run it. It is safe to re-run, and you **must re-run it after pulling updates** that change the schema.

**4. Run**
```bash
uv run streamlit run app.py
```
Open http://localhost:8501.

---

## Signing in

- **Merchant:** type the admin username (default `admin`) in the Email field, plus the admin password.
- **Customer:** use the **Sign up** tab (password of at least 8 characters). Depending on your Supabase settings, a verification email may need to be confirmed first.

After signing in as the merchant, add your products in **Product Management** first. The AI can only take orders for items on the menu.

---

## Configuration

**Environment variables** (`.env` locally, or Secrets on Streamlit Cloud):

| Variable | Description |
|---|---|
| `ILMU_API_KEY` / `ILMU_BASE_URL` / `ILMU_MODEL` | AI service settings |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Supabase anon key (sign-in / sign-up only) |
| `SUPABASE_SERVICE_KEY` | Supabase service_role key (server-side database access) |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | Optional. Default `admin` / `123456789` |

> ⚠️ Never commit `.env`. **Change the default admin password before deploying.**

**Business rules** (in `config.py`):

| Setting | Default | Meaning |
|---|---|---|
| `REMIND_AFTER_MINUTES` | `[0, 10]` | Minutes after the pickup time at which the merchant is reminded |
| `AUTO_CANCEL_AFTER_MINUTES` | `20` | Minutes after the pickup time at which an unready order is cancelled |
| `OVERDUE_CHECK_SECONDS` | `30` | How often the background checker runs |
| `TZ` | UTC+8 | Shop timezone, used for pickup times and daily sales |

---

## Deployment (Streamlit Community Cloud)

1. Push the repo to GitHub.
2. At [share.streamlit.io](https://share.streamlit.io), create an app with main file `app.py`.
3. Under **Advanced settings → Secrets**, add the variables above in TOML format, using a strong `ADMIN_PASSWORD`.
4. In Supabase, go to **Authentication → URL Configuration** and set the Site URL to your app's URL.
5. After pushing new code, open **Manage app → ⋮ → Reboot app** so every module reloads. If the update changed `supabase/schema.sql`, re-run it as well.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| **"Not configured" page** | A `SUPABASE_*` variable is missing. |
| **`AttributeError: module 'core.db' has no attribute ...`** after a deploy | Streamlit kept an old module in memory. Reboot the app (**Manage app → ⋮ → Reboot app**). |
| **Red banner on the Order Board about new database columns** | Re-run `supabase/schema.sql` in the Supabase SQL Editor, then refresh. |
| **Orders fail to save** | The database status constraint doesn't match `config.py`. Re-run `supabase/schema.sql`. |
| **The AI doesn't reply / "assistant temporarily unavailable"** | Check the `ILMU_*` variables. The Home Page shows the AI status. |
| **`DLL load failed ... Application Control policy`** on Windows | Reinstall pandas with `uv sync --reinstall-package pandas`. |
