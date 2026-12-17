"""Modules D & E — Demo Business Workspace (Products, Offers, Enquiries & Registration)."""

from __future__ import annotations

import html
import sys
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.nav import render_footer, render_topbar
from components.shop_card import format_discount_label
from db.connection import get_db
from services.businesses import create_business, get_business, list_businesses
from services.enquiries import list_enquiries
from services.offers import create_offer, delete_offer, list_offers, update_offer
from services.products import create_product, delete_product, list_products, update_product

st.set_page_config(
    page_title="Demo Business Workspace — LocalBiz Connect",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Workspace")

st.markdown(
    """
    <div class="lb-demo-banner">
      <strong>Demo Business Workspace</strong> — Public prototype with zero login.
      All additions, edits, and deletions are saved immediately to SQLite and appear live in Discover,
      Shop Profiles, Analytics, and Smart Picks.
    </div>
    """,
    unsafe_allow_html=True,
)

businesses = list_businesses(conn=conn)
if not businesses:
    st.warning("No businesses found. Visit Home to initialize demo shops.")
    render_footer()
    st.stop()

biz_map = {b["business_id"]: f"{b['name']} ({b['category']} • {b['neighbourhood']})" for b in businesses}
biz_ids = list(biz_map.keys())
default_id = st.session_state.get("workspace_business_id", biz_ids[0])
if default_id not in biz_map:
    default_id = biz_ids[0]

top_c1, top_c2 = st.columns([3, 1])
with top_c1:
    active_biz_id = st.selectbox(
        "Manage Shop",
        options=biz_ids,
        index=biz_ids.index(default_id),
        format_func=lambda bid: biz_map[bid],
    )
    st.session_state["workspace_business_id"] = active_biz_id
with top_c2:
    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    if st.button("View Public Shop Profile →", use_container_width=True):
        st.session_state["selected_business_id"] = active_biz_id
        st.switch_page("pages/2_Shop_Profile.py")

profile = get_business(active_biz_id, conn=conn)
active_biz = profile["business"]

tab_prod, tab_offer, tab_enq, tab_reg = st.tabs(
    [
        "📦 Products",
        "🏷️ Offers",
        "✉️ Enquiries",
        "🏪 Register Shop",
    ]
)

# --- TAB 1: PRODUCTS (MODULE D) ---
with tab_prod:
    products = list_products(business_id=active_biz_id, conn=conn)

    with st.expander("➕ Add New Product", expanded=(len(products) == 0)):
        with st.form("add_product_form", clear_on_submit=True):
            p_c1, p_c2 = st.columns([2, 1])
            with p_c1:
                new_p_name = st.text_input("Product Name *", placeholder="e.g. Organic Ragi Flour (1kg)")
            with p_c2:
                new_p_price = st.number_input("Price (₹) *", min_value=1.0, value=120.0, step=10.0)
            new_p_desc = st.text_area("Description", placeholder="Short helpful description for customers...")
            new_p_img = st.text_input("Image URL (optional)", placeholder="https://...")
            add_p_submit = st.form_submit_button("Add Product", type="primary")

            if add_p_submit:
                try:
                    pid = create_product(
                        business_id=active_biz_id,
                        name=new_p_name,
                        price=new_p_price,
                        description=new_p_desc,
                        image_url=new_p_img,
                        conn=conn,
                    )
                    st.success(f"Product #{pid} '{new_p_name}' added and live in Discover!")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    st.markdown(f"#### Catalogue for {active_biz['name']} ({len(products)} items)")
    if not products:
        st.info("No products yet. Use 'Add New Product' above to publish your first item.")
    else:
        for prod in products:
            pid = prod["product_id"]
            tag = "Seed Item" if prod["is_seed_data"] else "Live Added"
            with st.container(border=True):
                row_c1, row_c2 = st.columns([3, 1.3])
                with row_c1:
                    st.markdown(
                        f"**{html.escape(prod['name'])}** — `₹{prod['price']:.2f}` "
                        f"<span class='lb-badge lb-badge-neutral'>{tag}</span>",
                        unsafe_allow_html=True,
                    )
                    st.caption(prod.get("description") or "No description.")
                with row_c2:
                    b_edit, b_del = st.columns(2)
                    with b_edit:
                        edit_open = st.toggle("Edit", key=f"toggle_edit_prod_{pid}")
                    with b_del:
                        if st.button("Delete", key=f"del_prod_{pid}", use_container_width=True):
                            st.session_state[f"confirm_del_prod_{pid}"] = True

                if st.session_state.get(f"confirm_del_prod_{pid}"):
                    st.warning(f"Delete '{prod['name']}' permanently?")
                    c_yes, c_no = st.columns([1, 1])
                    with c_yes:
                        if st.button("Confirm Delete", key=f"yes_del_prod_{pid}", type="primary"):
                            delete_product(pid, conn=conn)
                            st.session_state.pop(f"confirm_del_prod_{pid}", None)
                            st.success("Product deleted.")
                            st.rerun()
                    with c_no:
                        if st.button("Cancel", key=f"no_del_prod_{pid}"):
                            st.session_state.pop(f"confirm_del_prod_{pid}", None)
                            st.rerun()

                if edit_open:
                    with st.form(f"edit_prod_form_{pid}"):
                        ec1, ec2 = st.columns([2, 1])
                        with ec1:
                            ed_name = st.text_input("Name *", value=prod["name"])
                        with ec2:
                            ed_price = st.number_input(
                                "Price (₹) *",
                                min_value=1.0,
                                value=float(prod["price"]),
                                step=10.0,
                            )
                        ed_desc = st.text_area("Description", value=prod.get("description") or "")
                        ed_img = st.text_input("Image URL", value=prod.get("image_url") or "")
                        if st.form_submit_button("Save Changes", type="primary"):
                            try:
                                update_product(
                                    pid,
                                    conn=conn,
                                    name=ed_name,
                                    price=ed_price,
                                    description=ed_desc,
                                    image_url=ed_img,
                                )
                                st.success("Product updated.")
                                st.rerun()
                            except ValueError as exc:
                                st.error(str(exc))

# --- TAB 2: OFFERS & PROMOTIONS (MODULE E) ---
with tab_offer:
    offers = list_offers(business_id=active_biz_id, active_only=False, conn=conn)
    shop_products = list_products(business_id=active_biz_id, conn=conn)
    prod_choices = {None: "Store-wide (All products)"}
    for sp in shop_products:
        prod_choices[sp["product_id"]] = sp["name"]

    with st.expander("➕ Create Promotional Offer", expanded=(len(offers) == 0)):
        with st.form("add_offer_form", clear_on_submit=True):
            o_title = st.text_input("Offer Title *", placeholder="e.g. Weekend Student Saver 15% Off")
            oc1, oc2, oc3 = st.columns(3)
            with oc1:
                o_prod = st.selectbox(
                    "Applies To",
                    options=list(prod_choices.keys()),
                    format_func=lambda k: prod_choices[k],
                )
            with oc2:
                o_type = st.selectbox("Discount Type", options=["percent", "flat"])
            with oc3:
                o_val = st.number_input("Discount Value *", min_value=1.0, value=15.0, step=5.0)
            od1, od2 = st.columns(2)
            with od1:
                o_from = st.date_input("Valid From *", value=date.today())
            with od2:
                o_to = st.date_input("Valid To *", value=date.today() + timedelta(days=14))
            o_desc = st.text_area("Offer Details", placeholder="Terms or highlight for customers...")
            if st.form_submit_button("Publish Offer", type="primary"):
                try:
                    oid = create_offer(
                        business_id=active_biz_id,
                        title=o_title,
                        discount_type=o_type,
                        discount_value=o_val,
                        valid_from=o_from,
                        valid_to=o_to,
                        product_id=o_prod,
                        description=o_desc,
                        conn=conn,
                    )
                    st.success(f"Offer #{oid} published!")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    st.markdown(f"#### Offers for {active_biz['name']} ({len(offers)})")
    if not offers:
        st.info("No offers created yet for this business.")
    else:
        for off in offers:
            oid = off["offer_id"]
            status_lbl = "Active" if off["is_active"] else "Inactive / Scheduled"
            with st.container(border=True):
                oc_left, oc_right = st.columns([3, 1.3])
                with oc_left:
                    st.markdown(
                        f"**{html.escape(off['title'])}** — "
                        f"`{format_discount_label(off)}` • *{status_lbl}*"
                    )
                    st.caption(
                        f"Target: {off.get('product_name') or 'Store-wide'} | "
                        f"Valid: {off['valid_from']} to {off['valid_to']}"
                    )
                    if off.get("description"):
                        st.write(off["description"])
                with oc_right:
                    oe_btn, od_btn = st.columns(2)
                    with oe_btn:
                        edit_off = st.toggle("Edit", key=f"toggle_edit_offer_{oid}")
                    with od_btn:
                        if st.button("Delete", key=f"del_offer_{oid}", use_container_width=True):
                            st.session_state[f"confirm_del_offer_{oid}"] = True

                if st.session_state.get(f"confirm_del_offer_{oid}"):
                    st.warning(f"Delete offer '{off['title']}'?")
                    cy, cn = st.columns(2)
                    with cy:
                        if st.button("Confirm Delete", key=f"yes_del_offer_{oid}", type="primary"):
                            delete_offer(oid, conn=conn)
                            st.session_state.pop(f"confirm_del_offer_{oid}", None)
                            st.success("Offer deleted.")
                            st.rerun()
                    with cn:
                        if st.button("Cancel", key=f"no_del_offer_{oid}"):
                            st.session_state.pop(f"confirm_del_offer_{oid}", None)
                            st.rerun()

                if edit_off:
                    with st.form(f"edit_offer_form_{oid}"):
                        eo_title = st.text_input("Title *", value=off["title"])
                        e1, e2 = st.columns(2)
                        with e1:
                            eo_type = st.selectbox(
                                "Discount Type",
                                options=["percent", "flat"],
                                index=0 if off["discount_type"] == "percent" else 1,
                            )
                        with e2:
                            eo_val = st.number_input(
                                "Discount Value *",
                                min_value=1.0,
                                value=float(off["discount_value"]),
                            )
                        d1, d2 = st.columns(2)
                        with d1:
                            eo_from = st.date_input("Valid From", value=date.fromisoformat(off["valid_from"]))
                        with d2:
                            eo_to = st.date_input("Valid To", value=date.fromisoformat(off["valid_to"]))
                        eo_desc = st.text_area("Description", value=off.get("description") or "")
                        if st.form_submit_button("Update Offer", type="primary"):
                            try:
                                update_offer(
                                    oid,
                                    conn=conn,
                                    title=eo_title,
                                    discount_type=eo_type,
                                    discount_value=eo_val,
                                    valid_from=eo_from,
                                    valid_to=eo_to,
                                    description=eo_desc,
                                )
                                st.success("Offer updated.")
                                st.rerun()
                            except ValueError as exc:
                                st.error(str(exc))

# --- TAB 3: CUSTOMER ENQUIRIES ---
with tab_enq:
    enquiries = list_enquiries(business_id=active_biz_id, limit=50, conn=conn)
    st.markdown(f"#### Received Enquiries for {active_biz['name']} ({len(enquiries)})")
    if not enquiries:
        st.info("No enquiries submitted for this shop yet. Submit one from the Shop Profile page!")
    else:
        for eq in enquiries:
            with st.container(border=True):
                st.markdown(
                    f"**{html.escape(eq['customer_name'])}** "
                    f"(`{html.escape(eq['customer_contact'])}`) • "
                    f"Item: *{html.escape(eq.get('product_name') or 'General Shop Enquiry')}*"
                )
                st.write(eq["message"])
                st.caption(f"Received at: {eq['created_at']}")

# --- TAB 4: REGISTER NEW SHOP (PPT OBJECTIVE 1) ---
with tab_reg:
    st.markdown("#### Register a New Local Shop (Demo Digital Storefront)")
    with st.form("register_shop_form", clear_on_submit=True):
        r1, r2, r3 = st.columns(3)
        with r1:
            rb_name = st.text_input("Business Name *", placeholder="e.g. Sri Sai Organic Millets")
        with r2:
            rb_cat = st.selectbox(
                "Category *",
                options=[
                    "Grocery",
                    "Food & Bakery",
                    "Apparel",
                    "Electronics",
                    "Books & Stationery",
                    "Home & Wellness",
                    "Services",
                ],
            )
        with r3:
            rb_hood = st.text_input("Neighbourhood *", placeholder="e.g. Yelahanka")
        r4, r5 = st.columns(2)
        with r4:
            rb_phone = st.text_input("Contact Phone", placeholder="+91 98xxx xxxxx")
        with r5:
            rb_email = st.text_input("Contact Email", placeholder="owner@shop.local")
        rb_addr = st.text_input("Street Address", placeholder="Shop No, Main Road, Bengaluru")
        rb_desc = st.text_area("About the Business", placeholder="What does this shop offer to nearby customers?")
        if st.form_submit_button("Create Digital Shop Profile", type="primary"):
            try:
                new_bid = create_business(
                    name=rb_name,
                    category=rb_cat,
                    neighbourhood=rb_hood,
                    address=rb_addr,
                    contact_phone=rb_phone,
                    contact_email=rb_email,
                    description=rb_desc,
                    conn=conn,
                )
                st.session_state["workspace_business_id"] = new_bid
                st.success(f"Shop '{rb_name}' created (ID #{new_bid})! Switch to Products tab to add items.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

render_footer()
