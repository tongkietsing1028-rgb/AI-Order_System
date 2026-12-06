# 🛍️ OrderFlow AI

**An AI customer-service assistant that takes orders for small businesses — so no order gets missed.**

## The problem

Many small merchants take orders through WhatsApp. It works at first, but as the shop gets busy:

- **Orders get missed** — messages are buried in a flood of chats.
- **Orders are hard to track** — nobody knows what is pending, being prepared, or ready for pickup.
- **No time to reply** — the owner is busy making the product, and customers wait (or leave).
- **Sales are unclear** — totals have to be added up by hand at the end of the day.

## The solution

OrderFlow AI puts an **AI in the role of customer service**:

1. **The AI chats with customers** in natural language (English / Malay), answers menu questions, and collects the order — items, quantities, notes and pickup time.
2. **The AI confirms the order** with the customer before it is placed, so mistakes are caught early. If it can't understand, it hands the customer over to the merchant.
3. **Every order lands in one merchant dashboard** — a board that tracks each order from *Pending → Preparing → Ready → Completed*, so nothing is lost.
4. **Daily sales are calculated automatically** — completed orders and revenue for today, at a glance.

All data (users, products, orders, chat history) is stored in **Supabase**.

## Features

**Customer side**
- Sign up / sign in with email and password
- Order by chatting with the AI, with a confirm step before placing
- Understands product aliases, typos and English / Malay names (fuzzy matching)
- "My Order" page to follow order status
- Gets a chat notification when the order is ready or cancelled

**Merchant side**
- **Dashboard** — orders per status, orders completed today, today's revenue, and customers who need manual help
- **Order board** — move each order through its stages, or cancel it
- **Product management** — price, aliases, minimum prep time, and availability (the AI tells customers when something is sold out and uses prep time to suggest the earliest pickup)

## Tech stack

| Part | Technology |
|---|---|
| Web app | Streamlit |
| Database & auth | Supabase (Postgres) |
| AI | OpenAI-compatible API (ILMU) |
| Product matching | RapidFuzz |

## Project structure

```
app.py                 Entry point: login and role-based navigation
config.py              Settings, status constants, timezone (UTC+8)
core/
  ai.py                LLM client, JSON parsing and cleanup
  prompt.py            Prompt templates
  matcher.py           Fuzzy product matching
  order_flow.py        Conversation / draft / order logic
  product_admin.py     Product edit validation
  notify.py            Order-ready / cancelled notifications
  auth.py              Supabase sign-in / sign-up
  db.py                Database access
  ui.py                Shared UI: login screen, session, role checks
views/                 Streamlit pages (admin_* and customer_*)
supabase/schema.sql    Database schema
```

## Getting started

**Requirements:** Python 3.14+, [uv](https://docs.astral.sh/uv/), a [Supabase](https://supabase.com) project, and an ILMU (OpenAI-compatible) API key.

**1. Install**
```bash
uv sync
```

**2. Configure** — copy `.env.example` to `.env` and fill it in:

| Variable | Description |
|---|---|
| `ILMU_API_KEY` / `ILMU_BASE_URL` / `ILMU_MODEL` | AI service settings |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Supabase anon key (sign-in / sign-up only) |
| `SUPABASE_SERVICE_KEY` | Supabase service_role key (server-side database access) |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | Optional. Default `admin` / `123456789` |

> ⚠️ Never commit `.env`. **Change the default admin password before deploying.**

**3. Create the database** — in Supabase open **SQL Editor → New query**, paste all of `supabase/schema.sql` and run it (safe to re-run).

**4. Run**
```bash
uv run streamlit run app.py
```
Open http://localhost:8501.

## Signing in

- **Merchant:** type the admin username (default `admin`) in the Email field, plus the admin password.
- **Customer:** use the **Sign up** tab (password of at least 8 characters). Depending on your Supabase settings, a verification email may need to be confirmed first.

After signing in as the merchant, add your products in **Product Management** — the AI can only take orders for items on the menu.

## Deployment (Streamlit Community Cloud)

1. Push the repo to GitHub.
2. At [share.streamlit.io](https://share.streamlit.io) create an app with main file `app.py`.
3. Under **Advanced settings → Secrets**, add the variables above in TOML format, using a strong `ADMIN_PASSWORD`.
4. In Supabase **Authentication → URL Configuration**, set the Site URL to your app URL.

## Troubleshooting

- **"Not configured" page** — a `SUPABASE_*` variable is missing.
- **Orders fail to save** — the database status constraint doesn't match `config.py`; re-run `supabase/schema.sql`.
- **`DLL load failed ... Application Control policy`** on Windows — reinstall pandas with `uv sync --reinstall-package pandas`.
