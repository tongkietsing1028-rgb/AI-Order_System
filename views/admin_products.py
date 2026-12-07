# Owner: Sin Yong En
import pandas as pd
import streamlit as st

import config
from core import db, product_admin, ui

ui.require_role(config.ROLE_ADMIN)  # must stay first

st.title("📦 Product Management")
st.caption(
    "Edit any cell in the table, or tick 🗑️ to delete a product, then click \"Save changes\". "
    "When a product is unavailable, the AI tells customers it's out for now. "
    "Min prep time is used to calculate the earliest possible pickup time. "
    "Add English and Malay aliases so the AI recognises how customers name things."
)

COLUMNS = ["id", "name", "aliases", "price", "min_prep_minutes", "is_available"]
DELETE_COL = "delete"

# Version numbers let us reset the table and form after a successful save
editor_version = st.session_state.get("editor_version", 0)
form_version = st.session_state.get("add_form_version", 0)


def save(old_rows: list[dict], new_rows: list[dict]) -> None:
    saved, deleted, errors = product_admin.save_product_table(old_rows, new_rows, DELETE_COL)
    if errors:
        for message in errors:
            st.error(message)
        return
    parts = []
    if saved:
        parts.append(f"saved changes to {saved} product(s)")
    if deleted:
        parts.append(f"deleted {deleted} product(s)")
    if parts:
        ui.flash(("; ".join(parts)).capitalize(), "success")
    else:
        ui.flash("No changes to save", "info")
    st.session_state["editor_version"] = editor_version + 1
    st.rerun()


@st.dialog("Delete products?")
def confirm_delete(old_rows: list[dict], new_rows: list[dict], names: list[str]) -> None:
    st.write("These products will be permanently deleted:")
    st.markdown("\n".join(f"- {n}" for n in names))
    st.caption(
        "Past orders keep the product's name and price. "
        "To hide a product only for now, untick \"Available\" instead."
    )
    left, right = st.columns(2)
    if left.button("🗑️ Delete and save", type="primary", width="stretch"):
        save(old_rows, new_rows)
    if right.button("Cancel", width="stretch"):
        st.rerun()

products = db.list_products()

if products:
    active = sum(1 for p in products if p["is_available"])
    st.write(f"{len(products)} products, {active} available")

    original = pd.DataFrame(products)[COLUMNS]
    original[DELETE_COL] = False
    edited = st.data_editor(
        original,
        hide_index=True,
        disabled=["id"],
        key=f"product_editor_{editor_version}",
        column_config={
            "id": st.column_config.NumberColumn("ID", width="small"),
            "name": st.column_config.TextColumn("Product name", required=True),
            "aliases": st.column_config.TextColumn("Aliases (comma separated)"),
            "price": st.column_config.NumberColumn(
                "Price (RM)", min_value=0.0, step=0.5, format="%.2f", required=True
            ),
            "min_prep_minutes": st.column_config.NumberColumn(
                "Min prep (minutes)", min_value=0, step=5, format="%d", required=True
            ),
            "is_available": st.column_config.CheckboxColumn("Available"),
            DELETE_COL: st.column_config.CheckboxColumn(
                "🗑️", width="small",
                help="Tick to delete this product, then click Save changes",
            ),
        },
    )

    old_rows = original.to_dict("records")
    new_rows = edited.to_dict("records")
    to_delete = [old["name"] for old, new in zip(old_rows, new_rows) if new.get(DELETE_COL)]

    if st.button("💾 Save changes", type="primary"):
        if to_delete:
            confirm_delete(old_rows, new_rows, to_delete)
        else:
            save(old_rows, new_rows)
else:
    st.info("No products yet. Add the first one below.")

st.divider()
st.subheader("➕ Add product")

with st.form(f"add_product_{form_version}"):
    c1, c2, c3 = st.columns(3)
    name = c1.text_input("Product name")
    price = c2.number_input(
        "Price (RM)", min_value=0.0, value=10.0, step=0.5, format="%.2f"
    )
    prep = c3.number_input("Min prep time (minutes)", min_value=0, value=30, step=5)
    aliases = st.text_input(
        "Aliases (comma separated, optional)",
        placeholder="e.g. mango cake, mango cheesecake, kek mangga",
    )
    submitted = st.form_submit_button("Add product", type="primary")

if submitted:
    ok, message = product_admin.add_product_checked(name, price, prep, aliases)
    if ok:
        ui.flash(message)
        st.session_state["add_form_version"] = form_version + 1
        st.rerun()
    else:
        st.error(message)