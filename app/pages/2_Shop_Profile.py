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

from components.nav import get_logged_in_owner, render_footer, render_topbar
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
logged_owner = get_logged_in_owner()
viewer_owner_id = int(logged_owner["user_id"]) if logged_owner else None

real_businesses = list_businesses(include_seed=False, conn=conn)
sample_businesses = list_businesses(seed_only=True, conn=conn)

# Check if a specific business_id was requested (e.g. from Discover, Home, or Owner preview)
query_biz = st.query_params.get("business_id")
requested_id: int | None = None
if query_biz and str(query_biz).isdigit():
    requested_id = int(query_biz)
elif st.session_state.get("selected_business_id"):
    requested_id = int(st.session_state["selected_business_id"])

requested_profile = (
    get_business(requested_id, viewer_owner_id=viewer_owner_id, conn=conn)
    if requested_id is not None
    else None
)

# Determine whether we are viewing Verified Community Shops or Sample Preview
default_mode_idx = 0
if requested_profile and int(requested_profile["business"].get("is_seed_data", 0)) == 1:
    default_mode_idx = 1
elif not real_businesses and not (
    requested_profile and int(requested_profile["business"].get("is_seed_data", 0)) == 0
):
    default_mode_idx = 0

mode = st.radio(
    "Marketplace View",
    options=["Verified Local Businesses", "Sample Demo Shops (Preview)"],
    index=default_mode_idx,
    horizontal=True,
)

if mode == "Verified Local Businesses":
    pool = list(real_businesses)
    # Include logged-in owner's own unapproved business if they specifically opened it to preview
    if (
        requested_profile is not None
        and int(requested_profile["business"].get("is_seed_data", 0)) == 0
        and all(b["business_id"] != requested_profile["business"]["business_id"] for b in pool)
    ):
        pool.insert(0, requested_profile["business"])
else:
    pool = list(sample_businesses)

if not pool:
    if mode == "Verified Local Businesses":
        st.info(
            "No verified local businesses are approved yet. Register a business or switch to "
            "'Sample Demo Shops (Preview)' above to explore a sample storefront."
        )
        c1, c2 = st.columns([1.4, 2.6])
        with c1:
            if st.button("📝 Register Your Business →", type="primary", use_container_width=True):
                st.switch_page("pages/6_Register_Business.py")
    else:
        st.warning("No sample preview shops available.")
    render_footer()
    st.stop()

biz_options = {b["business_id"]: f"{b['name']} ({b['neighbourhood']})" for b in pool}
biz_ids = list(biz_options.keys())
default_id = requested_id if requested_id in biz_options else biz_ids[0]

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

profile = get_business(chosen_id, viewer_owner_id=viewer_owner_id, conn=conn)
if profile is None:
    st.error("Selected shop is not publicly available.")
    render_footer()
    st.stop()

biz = profile["business"]
products = profile["products"]
offers = profile["offers"]
active_offers = [o for o in offers if o["is_active"]]
is_seed = int(biz.get("is_seed_data", 0)) == 1
event_source = "sample_preview" if is_seed else "live"

# Record a shop_view once per visit/switch for publicly visible businesses
is_publicly_approved = is_seed or biz.get("status") == "approved"
if is_publicly_approved and st.session_state.get("_last_viewed_shop_id") != chosen_id:
    record_view(chosen_id, product_id=None, source=event_source, conn=conn)
    st.session_state["_last_viewed_shop_id"] = chosen_id

if not is_seed and biz.get("status") != "approved":
    st.warning(
        f"Owner Preview Mode: This listing currently has status '{biz.get('status')}'. "
        "It will appear in the public marketplace once approved by an administrator."
    )

# Shop Profile Header
origin_tag = (
    '<span class="lb-badge lb-badge-neutral">Sample Demo Shop (Fictional Preview)</span>'
    if is_seed
    else '<span class="lb-badge lb-badge-green">Verified Community Business</span>'
)

st.markdown(
    f"""
    <div class="lb-hero-banner">
      <div style="margin-bottom:8px;">
        <span class="lb-badge lb-badge-green">{html.escape(biz['category'])}</span>
        <span class="lb-badge lb-badge-amber">{html.escape(biz['neighbourhood'])}</span>
        {origin_tag}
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
    st.info("No products listed yet for this shop.")
else:
    for row_start in range(0, len(products), 3):
        cols = st.columns(3)
        for col, prod in zip(cols, products[row_start : row_start + 3]):
            with col:
                prod_name = html.escape(prod["name"])
                prod_desc = html.escape(prod.get("description") or "Locally available product.")
                is_prod_seed = "Sample Item" if int(prod.get("is_seed_data", 0)) == 1 else "Store Item"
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
                        if is_publicly_approved:
                            record_view(
                                chosen_id,
                                product_id=prod["product_id"],
                                source=event_source,
                                conn=conn,
                            )
                        st.session_state["inspected_product"] = prod
                        st.toast(f"Viewing details for {prod['name']}")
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
            if ip.get("image_url"):
                st.image(ip["image_url"], width=260)
            st.write(ip.get("description") or "No extra description provided.")
            st.caption("Product interaction recorded for store analytics.")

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
                if is_publicly_approved:
                    record_offer_interaction(
                        offer["offer_id"],
                        interaction_type="profile_offer_claim",
                        source=event_source,
                        conn=conn,
                    )
                st.success(
                    f"Offer interest recorded for '{offer['title']}'! Show this screen in-store."
                )

# Customer Enquiry Form (Module F — open to customers with zero login)
st.markdown("---")
st.markdown("### Send an Enquiry (No Customer Account Needed)")
st.caption("Ask about stock, pricing, delivery, or bulk orders directly from this page.")

if not is_publicly_approved:
    st.info("Customer enquiries open automatically once this business is approved.")
else:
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
                        source=event_source,
                        conn=conn,
                    )
                    st.session_state["_last_enquiry_ts"] = time.time()
                    st.success(
                        f"Enquiry #{enq_id} saved and sent to {biz['name']}! "
                        "Thank you for supporting a local business."
                    )
                except ValueError as exc:
                    st.error(str(exc))

render_footer()
