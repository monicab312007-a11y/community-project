"""Modules C & F — Digital Shop Profile, Interaction Tracking & Customer Enquiry."""

from __future__ import annotations

import html
import sys
import time
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.nav import render_footer, render_topbar
from components.shop_card import render_offer_card
from db.connection import get_db
from services.businesses import get_business, list_businesses
from services.enquiries import submit_enquiry
from services.events import record_offer_interaction, record_view

st.set_page_config(
    page_title="Shop Profile — LocalBiz Connect",
    page_icon="🏪",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Shop Profile")

all_businesses = list_businesses(conn=conn)
if not all_businesses:
    st.warning("No businesses available yet. Visit Home to load demo data.")
    render_footer()
    st.stop()

biz_options = {b["business_id"]: f"{b['name']} ({b['neighbourhood']})" for b in all_businesses}
biz_ids = list(biz_options.keys())

# Resolve selected shop from query param or session state
query_biz = st.query_params.get("business_id")
if query_biz and str(query_biz).isdigit() and int(query_biz) in biz_options:
    default_id = int(query_biz)
elif st.session_state.get("selected_business_id") in biz_options:
    default_id = int(st.session_state["selected_business_id"])
else:
    default_id = biz_ids[0]

sel_col1, sel_col2 = st.columns([3, 1])
with sel_col1:
    chosen_id = st.selectbox(
        "Viewing Shop Profile",
        options=biz_ids,
        index=biz_ids.index(default_id),
        format_func=lambda bid: biz_options[bid],
    )
with sel_col2:
    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    if st.button("← Back to Discover", use_container_width=True):
        st.switch_page("pages/1_Discover.py")

st.session_state["selected_business_id"] = chosen_id

# Record a shop_view once per visit/switch to avoid inflated rerun counts
if st.session_state.get("_last_viewed_shop_id") != chosen_id:
    record_view(chosen_id, product_id=None, source="live", conn=conn)
    st.session_state["_last_viewed_shop_id"] = chosen_id

profile = get_business(chosen_id, conn=conn)
if profile is None:
    st.error("Selected shop could not be loaded.")
    render_footer()
    st.stop()

biz = profile["business"]
products = profile["products"]
offers = profile["offers"]
active_offers = [o for o in offers if o["is_active"]]

# Shop Profile Header
seed_tag = (
    '<span class="lb-badge lb-badge-neutral">Seed Demo Business</span>'
    if biz["is_seed_data"]
    else '<span class="lb-badge lb-badge-green">Added in Demo Workspace</span>'
)

st.markdown(
    f"""
    <div class="lb-hero-banner">
      <div style="margin-bottom:8px;">
        <span class="lb-badge lb-badge-green">{html.escape(biz['category'])}</span>
        <span class="lb-badge lb-badge-amber">{html.escape(biz['neighbourhood'])}</span>
        {seed_tag}
      </div>
      <h1 style="margin:0 0 8px 0;">{html.escape(biz['name'])}</h1>
      <p style="margin:0 0 12px 0;color:#374151;font-size:1.0rem;line-height:1.5;">
        {html.escape(biz.get('description') or '')}
      </p>
      <div style="display:flex;flex-wrap:wrap;gap:18px;font-size:0.88rem;color:#4B5563;">
        <span>📍 {html.escape(biz.get('address') or biz['neighbourhood'])}</span>
        <span>📞 {html.escape(biz.get('contact_phone') or 'N/A')}</span>
        <span>✉️ {html.escape(biz.get('contact_email') or 'N/A')}</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Products Catalogue
st.markdown(f"### Product Catalogue ({len(products)})")
if not products:
    st.info("No products listed yet for this shop. You can add products from the Demo Workspace.")
else:
    for row_start in range(0, len(products), 3):
        cols = st.columns(3)
        for col, prod in zip(cols, products[row_start : row_start + 3]):
            with col:
                prod_name = html.escape(prod["name"])
                prod_desc = html.escape(prod.get("description") or "Locally available product.")
                is_prod_seed = "Demo Item" if prod["is_seed_data"] else "Live Added"
                img_block = ""
                if prod.get("image_url"):
                    img_url = html.escape(prod["image_url"])
                    img_block = (
                        f'<img src="{img_url}" alt="{prod_name}" '
                        'style="width:100%;height:140px;object-fit:cover;border-radius:10px;margin-bottom:10px;" />'
                    )
                st.markdown(
                    f"""
                    <div class="lb-card">
                      {img_block}
                      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                        <span class="lb-badge lb-badge-green">₹{prod['price']:.2f}</span>
                        <span class="lb-badge lb-badge-neutral">{is_prod_seed}</span>
                      </div>
                      <h4 style="margin:0 0 6px 0;font-size:1.02rem;">{prod_name}</h4>
                      <p style="font-size:0.86rem;color:#4B5563;margin:0;">{prod_desc}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                b1, b2 = st.columns(2)
                with b1:
                    if st.button(
                        "👁️ Details",
                        key=f"prod_view_{prod['product_id']}",
                        use_container_width=True,
                    ):
                        record_view(
                            chosen_id,
                            product_id=prod["product_id"],
                            source="live",
                            conn=conn,
                        )
                        st.session_state["inspected_product"] = prod
                        st.toast(f"Recorded product view for {prod['name']}")
                with b2:
                    if st.button(
                        "✉️ Enquire",
                        key=f"prod_enq_{prod['product_id']}",
                        use_container_width=True,
                    ):
                        st.session_state["enquiry_product_id"] = prod["product_id"]
                        st.toast(f"Selected '{prod['name']}' in the enquiry form below.")
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

if st.session_state.get("inspected_product"):
    ip = st.session_state["inspected_product"]
    if ip["business_id"] == chosen_id:
        with st.expander(f"Product Detail Spotlight — {ip['name']} (₹{ip['price']:.2f})", expanded=True):
            st.write(ip.get("description") or "No extra description provided.")
            st.caption("A `product_view` event has been recorded in SQLite and is immediately reflected on the Analytics Dashboard.")

# Active Offers
st.markdown(f"### Active Offers & Promotions ({len(active_offers)})")
if not active_offers:
    st.info("No active promotional offers at this moment.")
else:
    off_cols = st.columns(min(len(active_offers), 3))
    for idx, offer in enumerate(active_offers):
        with off_cols[idx % 3]:
            render_offer_card(offer)
            if st.button(
                "🎟️ Claim / Save Offer Interest",
                key=f"claim_offer_{offer['offer_id']}",
                use_container_width=True,
            ):
                record_offer_interaction(
                    offer["offer_id"],
                    interaction_type="profile_offer_claim",
                    source="live",
                    conn=conn,
                )
                st.success(
                    f"Offer interest recorded for '{offer['title']}'! Show this screen in-store."
                )

# Customer Enquiry Form (Module F)
st.markdown("---")
st.markdown("### Send an Enquiry (No Account Needed)")
st.caption("Questions about stock, pricing, bulk student orders, or pickup timings? Send a direct enquiry.")

product_choices = {None: "General Shop Enquiry"}
for p in products:
    product_choices[p["product_id"]] = f"{p['name']} (₹{p['price']:.0f})"

default_prod_choice = st.session_state.get("enquiry_product_id")
if default_prod_choice not in product_choices:
    default_prod_choice = None
prod_choice_keys = list(product_choices.keys())

with st.form("customer_enquiry_form", clear_on_submit=True):
    eq_prod = st.selectbox(
        "Regarding",
        options=prod_choice_keys,
        index=prod_choice_keys.index(default_prod_choice),
        format_func=lambda pid: product_choices[pid],
    )
    c1, c2 = st.columns(2)
    with c1:
        cust_name = st.text_input("Your Name *", placeholder="e.g. Aarav Nair")
    with c2:
        cust_contact = st.text_input("Phone or Email *", placeholder="e.g. +91 98xxx xxxxx or email")
    cust_msg = st.text_area(
        "Message *",
        placeholder="Ask about availability, custom order, or offer validity...",
        height=100,
    )
    # Honeypot spam check (hidden from normal users via caption / blank leave)
    honeypot = st.text_input(
        "Leave this field blank",
        value="",
        help="Anti-spam verification field — leave empty.",
        label_visibility="collapsed",
    )
    submitted = st.form_submit_button("Send Enquiry →", type="primary")

    if submitted:
        last_ts = float(st.session_state.get("_last_enquiry_ts", 0.0))
        if honeypot.strip():
            st.error("Submission rejected by spam check.")
        elif time.time() - last_ts < 3.0:
            st.warning("Please wait a few seconds before submitting another enquiry.")
        else:
            try:
                enq_id = submit_enquiry(
                    business_id=chosen_id,
                    product_id=eq_prod,
                    customer_name=cust_name,
                    customer_contact=cust_contact,
                    message=cust_msg,
                    source="live",
                    conn=conn,
                )
                st.session_state["_last_enquiry_ts"] = time.time()
                st.success(
                    f"Enquiry #{enq_id} saved! The business owner can view it in the Demo Workspace, "
                    "and your interaction has been logged to Analytics."
                )
            except ValueError as exc:
                st.error(str(exc))

render_footer()
