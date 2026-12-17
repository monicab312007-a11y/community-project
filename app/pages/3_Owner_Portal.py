"""Business Owner Login & Isolated Owner Dashboard (Modules D, E, F, G, H)."""

from __future__ import annotations

import html
import sys
from datetime import date, timedelta
from pathlib import Path

import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.nav import get_logged_in_owner, logout_owner, render_footer, render_topbar
from components.shop_card import format_discount_label
from db.connection import get_db
from services.analytics import get_analytics_summary, get_popular_products
from services.auth import authenticate_owner
from services.businesses import get_business, list_owner_businesses, update_business_profile
from services.enquiries import list_enquiries
from services.offers import create_offer, delete_offer, list_offers, update_offer
from services.products import (
    create_product,
    delete_product,
    encode_uploaded_image,
    list_products,
    update_product,
)
from services.recommendations import get_recommendations_report

st.set_page_config(
    page_title="Owner Portal — LocalBiz Connect",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Owner Portal")

CATEGORIES = [
    "Grocery",
    "Food & Bakery",
    "Apparel",
    "Electronics",
    "Books & Stationery",
    "Home & Wellness",
    "Services",
    "Pharmacy & Healthcare",
    "Other Local Retail",
]

owner = get_logged_in_owner()

# --- UNAUTHENTICATED VIEW: OWNER LOGIN ---
if owner is None:
    st.markdown("## Business Owner Login")
    st.caption(
        "Sign in with your registered owner email and password to manage your shop, products, "
        "offers, customer enquiries, analytics, and smart promotional picks."
    )

    col_form, col_info = st.columns([1.4, 1.1])
    with col_form:
        with st.form("owner_login_form"):
            login_email = st.text_input("Owner Email", placeholder="you@yourshop.com")
            login_password = st.text_input("Password", type="password", placeholder="Enter your password")
            login_btn = st.form_submit_button("Log In to Owner Dashboard →", type="primary", use_container_width=True)

            if login_btn:
                user = authenticate_owner(login_email, login_password, conn=conn)
                if user is None:
                    st.error("Invalid email or password. Please check your credentials and try again.")
                else:
                    st.session_state["auth_owner"] = user
                    st.session_state.pop("registered_notice", None)
                    st.success(f"Welcome back, {user['full_name']}!")
                    st.rerun()

    with col_info:
        st.markdown(
            """
            <div class="lb-glass-card">
              <h4 style="margin:0 0 8px 0;color:#2F6F4E;">New Local Business Owner?</h4>
              <p style="font-size:0.92rem;color:#4B5563;line-height:1.5;margin-bottom:12px;">
                Register your business once to get your own private management dashboard, real customer
                interaction analytics, and automated promotional suggestions.
              </p>
              <ul style="font-size:0.88rem;color:#4B5563;padding-left:18px;margin:0;">
                <li>Each owner manages only their own business data</li>
                <li>Listings go live after administrator approval</li>
                <li>Customers discover your shop with zero login friction</li>
              </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        if st.button("📝 Register Your Business →", use_container_width=True):
            st.switch_page("pages/6_Register_Business.py")

    render_footer()
    st.stop()

# --- AUTHENTICATED OWNER DASHBOARD ---
owner_id = int(owner["user_id"])
owned_businesses = list_owner_businesses(owner_id, conn=conn)

hdr_l, hdr_r = st.columns([3.4, 1.0])
with hdr_l:
    st.markdown(f"## Owner Dashboard — {html.escape(owner['full_name'])}")
    st.caption(f"Signed in as `{owner['email']}` • Private business workspace")
with hdr_r:
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    if st.button("🚪 Log Out", use_container_width=True):
        logout_owner()
        st.rerun()

if not owned_businesses:
    st.warning("No business is currently linked to your account.")
    render_footer()
    st.stop()

biz = owned_businesses[0]
biz_id = int(biz["business_id"])
status = str(biz["status"])

status_messages = {
    "pending": (
        "warning",
        "⏳ **Pending Administrator Approval** — You can already set up your shop profile, products, "
        "and offers below. Your shop will appear in the public Discover marketplace as soon as an administrator approves it.",
    ),
    "approved": (
        "success",
        "✅ **Approved & Live in Marketplace** — Customers can discover your shop, browse your products/offers, and send enquiries.",
    ),
    "rejected": (
        "error",
        f"❌ **Registration Not Approved** — Reason: {biz.get('rejection_reason') or 'Please update your shop details and contact the administrator.'}",
    ),
    "suspended": (
        "error",
        f"⛔ **Listing Temporarily Suspended** — Reason: {biz.get('rejection_reason') or 'Contact the administrator for details.'}",
    ),
}
msg_kind, msg_text = status_messages.get(status, ("info", f"Current status: {status}"))
getattr(st, msg_kind)(msg_text)

act_c1, act_c2 = st.columns([2, 2])
with act_c1:
    if st.button("👁️ Preview My Public Shop Profile", use_container_width=True):
        st.session_state["selected_business_id"] = biz_id
        st.switch_page("pages/2_Shop_Profile.py")

tab_prod, tab_offer, tab_enq, tab_analytics, tab_recs, tab_profile = st.tabs(
    [
        "📦 My Products",
        "🏷️ My Offers",
        "✉️ Enquiries",
        "📊 My Analytics",
        "💡 Smart Picks",
        "🏪 Business Profile",
    ]
)

# --- TAB 1: PRODUCTS (OWNER-SCOPED) ---
with tab_prod:
    products = list_products(business_id=biz_id, owner_id=owner_id, conn=conn)

    with st.expander("➕ Add New Product", expanded=(len(products) == 0)):
        with st.form("owner_add_product_form", clear_on_submit=True):
            p_c1, p_c2 = st.columns([2, 1])
            with p_c1:
                new_p_name = st.text_input("Product Name *", placeholder="e.g. Cold-Pressed Sesame Oil (1L)")
            with p_c2:
                new_p_price = st.number_input("Price (₹) *", min_value=1.0, value=150.0, step=10.0)
            new_p_desc = st.text_area("Description", placeholder="Key features, pack size, or availability...")
            img_c1, img_c2 = st.columns(2)
            with img_c1:
                uploaded_img = st.file_uploader(
                    "Upload Product Image (PNG/JPG/WEBP, max 1.5 MB)",
                    type=["png", "jpg", "jpeg", "webp"],
                    key="owner_new_prod_upload",
                )
            with img_c2:
                new_p_img_url = st.text_input("Or Paste Image URL (optional)", placeholder="https://...")
            add_p_submit = st.form_submit_button("Add Product", type="primary")

            if add_p_submit:
                try:
                    final_img = new_p_img_url.strip()
                    if uploaded_img is not None:
                        final_img = encode_uploaded_image(uploaded_img.getvalue(), uploaded_img.type)
                    pid = create_product(
                        business_id=biz_id,
                        name=new_p_name,
                        price=new_p_price,
                        description=new_p_desc,
                        image_url=final_img,
                        owner_id=owner_id,
                        conn=conn,
                    )
                    st.success(f"Product #{pid} '{new_p_name}' added to your storefront!")
                    st.rerun()
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))

    st.markdown(f"#### Catalogue for {html.escape(biz['name'])} ({len(products)} items)")
    if not products:
        st.info("You have not added any products yet. Use 'Add New Product' above to get started.")
    else:
        for prod in products:
            pid = prod["product_id"]
            with st.container(border=True):
                row_c1, row_c2 = st.columns([3, 1.3])
                with row_c1:
                    if prod.get("image_url"):
                        st.image(prod["image_url"], width=110)
                    st.markdown(f"**{html.escape(prod['name'])}** — `₹{prod['price']:.2f}`")
                    st.caption(prod.get("description") or "No description.")
                with row_c2:
                    b_edit, b_del = st.columns(2)
                    with b_edit:
                        edit_open = st.toggle("Edit", key=f"owner_toggle_edit_prod_{pid}")
                    with b_del:
                        if st.button("Delete", key=f"owner_del_prod_{pid}", use_container_width=True):
                            st.session_state[f"owner_confirm_del_prod_{pid}"] = True

                if st.session_state.get(f"owner_confirm_del_prod_{pid}"):
                    st.warning(f"Delete '{prod['name']}' permanently?")
                    c_yes, c_no = st.columns(2)
                    with c_yes:
                        if st.button("Confirm Delete", key=f"owner_yes_del_prod_{pid}", type="primary"):
                            try:
                                delete_product(pid, owner_id=owner_id, conn=conn)
                                st.session_state.pop(f"owner_confirm_del_prod_{pid}", None)
                                st.success("Product deleted.")
                                st.rerun()
                            except (ValueError, PermissionError) as exc:
                                st.error(str(exc))
                    with c_no:
                        if st.button("Cancel", key=f"owner_no_del_prod_{pid}"):
                            st.session_state.pop(f"owner_confirm_del_prod_{pid}", None)
                            st.rerun()

                if edit_open:
                    with st.form(f"owner_edit_prod_form_{pid}"):
                        ec1, ec2 = st.columns([2, 1])
                        with ec1:
                            ed_name = st.text_input("Name *", value=prod["name"])
                        with ec2:
                            ed_price = st.number_input(
                                "Price (₹) *", min_value=1.0, value=float(prod["price"]), step=10.0
                            )
                        ed_desc = st.text_area("Description", value=prod.get("description") or "")
                        ed_upload = st.file_uploader(
                            "Replace Image (optional)",
                            type=["png", "jpg", "jpeg", "webp"],
                            key=f"owner_edit_upload_{pid}",
                        )
                        ed_img = st.text_input(
                            "Image URL (leave as-is to keep current image)",
                            value="" if (prod.get("image_url") or "").startswith("data:") else (prod.get("image_url") or ""),
                        )
                        clear_img = st.checkbox("Remove existing image", key=f"owner_clear_img_{pid}")
                        if st.form_submit_button("Save Changes", type="primary"):
                            try:
                                final_ed_img = prod.get("image_url") or ""
                                if clear_img:
                                    final_ed_img = ""
                                elif ed_upload is not None:
                                    final_ed_img = encode_uploaded_image(ed_upload.getvalue(), ed_upload.type)
                                elif ed_img.strip():
                                    final_ed_img = ed_img.strip()
                                update_product(
                                    pid,
                                    owner_id=owner_id,
                                    conn=conn,
                                    name=ed_name,
                                    price=ed_price,
                                    description=ed_desc,
                                    image_url=final_ed_img,
                                )
                                st.success("Product updated.")
                                st.rerun()
                            except (ValueError, PermissionError) as exc:
                                st.error(str(exc))

# --- TAB 2: OFFERS (OWNER-SCOPED) ---
with tab_offer:
    offers = list_offers(business_id=biz_id, active_only=False, owner_id=owner_id, conn=conn)
    shop_products = list_products(business_id=biz_id, owner_id=owner_id, conn=conn)
    prod_choices = {None: "Store-wide (All products)"}
    for sp in shop_products:
        prod_choices[sp["product_id"]] = sp["name"]

    with st.expander("➕ Create Promotional Offer", expanded=(len(offers) == 0)):
        with st.form("owner_add_offer_form", clear_on_submit=True):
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
            o_desc = st.text_area("Offer Details", placeholder="Terms or highlight for nearby shoppers...")
            if st.form_submit_button("Publish Offer", type="primary"):
                try:
                    oid = create_offer(
                        business_id=biz_id,
                        title=o_title,
                        discount_type=o_type,
                        discount_value=o_val,
                        valid_from=o_from,
                        valid_to=o_to,
                        product_id=o_prod,
                        description=o_desc,
                        owner_id=owner_id,
                        conn=conn,
                    )
                    st.success(f"Offer #{oid} published!")
                    st.rerun()
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))

    st.markdown(f"#### Offers for {html.escape(biz['name'])} ({len(offers)})")
    if not offers:
        st.info("No offers created yet for your shop.")
    else:
        for off in offers:
            oid = off["offer_id"]
            status_lbl = "Active" if off["is_active"] else "Inactive / Scheduled"
            with st.container(border=True):
                oc_left, oc_right = st.columns([3, 1.3])
                with oc_left:
                    st.markdown(
                        f"**{html.escape(off['title'])}** — `{format_discount_label(off)}` • *{status_lbl}*"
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
                        edit_off = st.toggle("Edit", key=f"owner_toggle_edit_offer_{oid}")
                    with od_btn:
                        if st.button("Delete", key=f"owner_del_offer_{oid}", use_container_width=True):
                            st.session_state[f"owner_confirm_del_offer_{oid}"] = True

                if st.session_state.get(f"owner_confirm_del_offer_{oid}"):
                    st.warning(f"Delete offer '{off['title']}'?")
                    cy, cn = st.columns(2)
                    with cy:
                        if st.button("Confirm Delete", key=f"owner_yes_del_offer_{oid}", type="primary"):
                            delete_offer(oid, owner_id=owner_id, conn=conn)
                            st.session_state.pop(f"owner_confirm_del_offer_{oid}", None)
                            st.success("Offer deleted.")
                            st.rerun()
                    with cn:
                        if st.button("Cancel", key=f"owner_no_del_offer_{oid}"):
                            st.session_state.pop(f"owner_confirm_del_offer_{oid}", None)
                            st.rerun()

                if edit_off:
                    with st.form(f"owner_edit_offer_form_{oid}"):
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
                                "Discount Value *", min_value=1.0, value=float(off["discount_value"])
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
                                    owner_id=owner_id,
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
                            except (ValueError, PermissionError) as exc:
                                st.error(str(exc))

# --- TAB 3: ENQUIRIES (OWNER-SCOPED) ---
with tab_enq:
    enquiries = list_enquiries(business_id=biz_id, owner_id=owner_id, limit=50, conn=conn)
    st.markdown(f"#### Customer Enquiries for {html.escape(biz['name'])} ({len(enquiries)})")
    if not enquiries:
        st.info("No customer enquiries received yet.")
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

# --- TAB 4: OWNER-ONLY ANALYTICS ---
with tab_analytics:
    st.markdown(f"#### Analytics for {html.escape(biz['name'])} (Real Recorded Activity Only)")
    d1, d2 = st.columns(2)
    with d1:
        a_from = st.date_input("From Date", value=date.today() - timedelta(days=30), key="own_ana_from")
    with d2:
        a_to = st.date_input("To Date", value=date.today(), key="own_ana_to")

    if a_to < a_from:
        st.error("'To Date' must be on or after 'From Date'.")
    else:
        summary = get_analytics_summary(
            date_from=a_from,
            date_to=a_to,
            business_id=biz_id,
            owner_id=owner_id,
            scope="real",
            conn=conn,
        )
        pop_df = get_popular_products(
            limit=8,
            date_from=a_from,
            date_to=a_to,
            business_id=biz_id,
            owner_id=owner_id,
            scope="real",
            conn=conn,
        )

        ak1, ak2, ak3, ak4 = st.columns(4)
        for col, lbl, val in [
            (ak1, "Products Listed", summary["total_products"]),
            (ak2, "Shop & Product Views", summary["total_views"]),
            (ak3, "Offer Clicks", summary["offer_interactions"]),
            (ak4, "Customer Enquiries", summary["total_enquiries"]),
        ]:
            with col:
                st.markdown(
                    f"""
                    <div class="lb-kpi">
                      <div class="lb-kpi-label">{lbl}</div>
                      <div class="lb-kpi-value">{val}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        if summary["total_events"] == 0:
            st.info(
                "No real customer interactions recorded for your shop in this date range yet. "
                "Once approved, every customer visit, product detail click, offer click, and enquiry appears here."
            )
        else:
            ch1, ch2 = st.columns(2)
            with ch1:
                fig_t = px.area(
                    summary["events_over_time"],
                    x="event_date",
                    y="count",
                    color="event_type",
                    markers=True,
                    title="Your Storefront Engagement Over Time",
                )
                fig_t.update_layout(height=320, margin=dict(l=10, r=10, t=40, b=10))
                st.plotly_chart(fig_t, use_container_width=True)
            with ch2:
                if pop_df.empty:
                    st.info("No product-specific interactions recorded yet.")
                else:
                    fig_p = px.bar(
                        pop_df.sort_values("total_interactions", ascending=True),
                        x="total_interactions",
                        y="product_name",
                        orientation="h",
                        title="Most Popular Products in Your Shop",
                    )
                    fig_p.update_layout(height=320, margin=dict(l=10, r=10, t=40, b=10))
                    st.plotly_chart(fig_p, use_container_width=True)

# --- TAB 5: OWNER-ONLY SMART RECOMMENDATIONS ---
with tab_recs:
    st.markdown(f"#### Smart Promotional Picks for {html.escape(biz['name'])}")
    report = get_recommendations_report(biz_id, owner_id=owner_id, conn=conn)
    if report["status"] == "insufficient_data":
        st.info(
            f"Not enough real customer activity yet ({report['total_events']} of "
            f"{report['min_required']} minimum recorded interactions). As customers browse your "
            "approved storefront, tailored promotional recommendations will unlock automatically."
        )
    else:
        for idx, rec in enumerate(report["recommendations"]):
            prio = rec["priority"]
            badge_cls = "lb-badge-amber" if prio == "High" else "lb-badge-green"
            st.markdown(
                f"""
                <div class="lb-card" style="margin-bottom:10px;">
                  <div style="margin-bottom:8px;">
                    <span class="lb-badge {badge_cls}">{html.escape(prio)} Priority</span>
                    <span class="lb-badge lb-badge-neutral">{html.escape(rec['category'])}</span>
                  </div>
                  <h4 style="margin:0 0 6px 0;">{html.escape(rec['title'])}</h4>
                  <p style="margin:0;color:#374151;font-size:0.94rem;">
                    <strong>Recommended Action:</strong> {html.escape(rec['action'])}
                  </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.expander(f"Why am I seeing this? ({rec['rule_name']})", expanded=(idx == 0)):
                st.write(rec["explanation"])
                st.json(rec["metrics"])

# --- TAB 6: EDIT BUSINESS PROFILE (OWNER-SCOPED) ---
with tab_profile:
    st.markdown("#### Update Your Business Profile")
    fresh_profile = get_business(biz_id, viewer_owner_id=owner_id, conn=conn)["business"]
    cat_index = CATEGORIES.index(fresh_profile["category"]) if fresh_profile["category"] in CATEGORIES else 0

    with st.form("owner_edit_profile_form"):
        ep1, ep2, ep3 = st.columns(3)
        with ep1:
            up_name = st.text_input("Business Name *", value=fresh_profile["name"])
        with ep2:
            up_cat = st.selectbox("Category *", options=CATEGORIES, index=cat_index)
        with ep3:
            up_hood = st.text_input("Location / Neighbourhood *", value=fresh_profile["neighbourhood"])

        up_addr = st.text_input("Address", value=fresh_profile.get("address") or "")
        ep4, ep5 = st.columns(2)
        with ep4:
            up_phone = st.text_input("Public Contact Phone", value=fresh_profile.get("contact_phone") or "")
        with ep5:
            up_email = st.text_input("Public Contact Email", value=fresh_profile.get("contact_email") or "")
        up_desc = st.text_area("Business Description", value=fresh_profile.get("description") or "", height=110)

        if st.form_submit_button("Save Profile Changes", type="primary"):
            try:
                update_business_profile(
                    business_id=biz_id,
                    owner_id=owner_id,
                    name=up_name,
                    category=up_cat,
                    neighbourhood=up_hood,
                    address=up_addr,
                    contact_phone=up_phone,
                    contact_email=up_email,
                    description=up_desc,
                    conn=conn,
                )
                st.success("Business profile updated!")
                st.rerun()
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))

render_footer()
