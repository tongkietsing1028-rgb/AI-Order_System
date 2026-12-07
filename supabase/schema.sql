-- ============================================================
-- OrderFlow AI: Supabase database schema
-- Usage: Supabase dashboard -> SQL Editor -> New query -> paste the whole file -> Run
-- Safe to re-run (everything uses if not exists / or replace); existing data is kept.
-- ============================================================

-- ---------- User profiles (mirrors Supabase Auth's auth.users) ----------
create table if not exists public.profiles (
    id           uuid primary key references auth.users (id) on delete cascade,
    email        text not null,
    display_name text not null default '',
    role         text not null default 'customer' check (role in ('customer', 'admin')),
    created_at   timestamptz not null default now()
);

-- Only one admin is allowed in the whole system: enforced by the database, so a bug in the app can't create a second one
create unique index if not exists profiles_one_admin on public.profiles ((role)) where role = 'admin';

-- ---------- Products ----------
create table if not exists public.products (
    id               bigint generated always as identity primary key,
    name             text not null check (length(btrim(name)) > 0),
    aliases          text not null default '',
    price            numeric(10, 2) not null check (price >= 0),
    is_available     boolean not null default true,
    min_prep_minutes integer not null default 0 check (min_prep_minutes >= 0)
);
-- Product names must be unique, case-insensitive
create unique index if not exists products_name_lower_key on public.products (lower(name));

-- ---------- Orders ----------
-- The status strings must exactly match STATUS_* in config.py
create table if not exists public.orders (
    id                 bigint generated always as identity primary key,
    customer_id        uuid not null references public.profiles (id),
    customer_name      text not null default '',
    status             text not null check (status in ('pending', 'preparing', 'ready', 'completed', 'cancelled')),
    total_price        numeric(10, 2) not null check (total_price >= 0),
    pickup_time        timestamptz,
    created_at         timestamptz not null default now(),
    estimated_ready_at timestamptz,
    completed_at       timestamptz
);
create index if not exists orders_status_idx   on public.orders (status);
create index if not exists orders_customer_idx on public.orders (customer_id, id desc);
create index if not exists orders_created_idx  on public.orders (created_at);
-- Sales history: completed orders by completion time
create index if not exists orders_completed_idx on public.orders (completed_at) where status = 'completed';

-- Overdue reminders and cancellation source (added later; safe to re-run on an existing database)
-- cancelled_by: 'merchant' (shop cancelled), 'customer' (customer cancelled), 'auto' (overdue, cancelled by the system)
alter table public.orders add column if not exists cancelled_by   text check (cancelled_by in ('merchant', 'customer', 'auto'));
alter table public.orders add column if not exists cancelled_at   timestamptz;
alter table public.orders add column if not exists reminder_count integer not null default 0;
create index if not exists orders_cancelled_idx on public.orders (cancelled_at) where status = 'cancelled';

-- Order items: store the name and unit price at order time, so later price changes or removals don't corrupt historical reports
create table if not exists public.order_items (
    id           bigint generated always as identity primary key,
    order_id     bigint not null references public.orders (id) on delete cascade,
    product_id   bigint references public.products (id) on delete set null,
    product_name text not null,
    unit_price   numeric(10, 2) not null check (unit_price >= 0),
    quantity     integer not null check (quantity > 0),
    note         text not null default ''
);
create index if not exists order_items_order_idx on public.order_items (order_id);

-- ---------- Chat messages ----------
create table if not exists public.messages (
    id          bigint generated always as identity primary key,
    customer_id uuid not null references public.profiles (id) on delete cascade,
    role        text not null check (role in ('user', 'ai', 'merchant')),
    content     text not null,
    created_at  timestamptz not null default now()
);
create index if not exists messages_customer_idx on public.messages (customer_id, id desc);

-- ---------- Draft orders (a customer's in-progress order) ----------
create table if not exists public.drafts (
    customer_id uuid primary key references public.profiles (id) on delete cascade,
    data        jsonb not null,
    updated_at  timestamptz not null default now()
);

-- ---------- Needs manual handling ----------
create table if not exists public.handoffs (
    id          bigint generated always as identity primary key,
    customer_id uuid not null references public.profiles (id) on delete cascade,
    reason      text not null default '',
    resolved    boolean not null default false,
    created_at  timestamptz not null default now()
);
-- A customer can have only one unresolved record at a time
create unique index if not exists handoffs_one_open_per_customer
    on public.handoffs (customer_id) where not resolved;

-- ---------- Atomic order creation: the order and its items are written in one transaction, never half-written ----------
create or replace function public.create_order(
    p_customer_id        uuid,
    p_customer_name      text,
    p_items              jsonb,
    p_pickup_time        timestamptz,
    p_total_price        numeric,
    p_estimated_ready_at timestamptz,
    p_created_at         timestamptz default null
) returns bigint
language plpgsql
as $$
declare
    v_order_id bigint;
begin
    if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
        raise exception 'order must have at least one item' using errcode = '22023';
    end if;

    insert into public.orders
        (customer_id, customer_name, status, total_price, pickup_time, created_at, estimated_ready_at)
    values
        (p_customer_id, coalesce(p_customer_name, ''), 'pending', p_total_price,
         p_pickup_time, coalesce(p_created_at, now()), p_estimated_ready_at)
    returning id into v_order_id;

    insert into public.order_items (order_id, product_id, product_name, unit_price, quantity, note)
    select v_order_id, x.product_id, x.name, x.price, x.qty, coalesce(x.note, '')
    from jsonb_to_recordset(p_items)
         as x (product_id bigint, name text, price numeric, qty integer, note text);

    return v_order_id;
end;
$$;

-- ============================================================
-- Security: the app only accesses the database server-side with the service_role key; the browser never connects to Supabase directly.
-- So RLS is enabled on every table with no policies (= deny all by default),
-- and anon / authenticated privileges are revoked. Even if the anon key leaks, no data can be read.
-- ============================================================
alter table public.profiles    enable row level security;
alter table public.products    enable row level security;
alter table public.orders      enable row level security;
alter table public.order_items enable row level security;
alter table public.messages    enable row level security;
alter table public.drafts      enable row level security;
alter table public.handoffs    enable row level security;

revoke all on public.profiles, public.products, public.orders, public.order_items,
              public.messages, public.drafts, public.handoffs
    from anon, authenticated;

-- Functions are callable by anyone by default; revoke explicitly and leave it to service_role only
revoke execute on function public.create_order(uuid, text, jsonb, timestamptz, numeric, timestamptz, timestamptz)
    from public, anon, authenticated;
grant execute on function public.create_order(uuid, text, jsonb, timestamptz, numeric, timestamptz, timestamptz)
    to service_role;
