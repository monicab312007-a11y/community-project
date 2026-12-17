"""Administrator Moderation & Business Approval Console."""

from __future__ import annotations

import html
import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.nav import render_footer, render_topbar
from db.connection import get_db
from services.admin import (
    get_admin_summary,
    is_admin_configured,
    list_businesses_for_admin,
    set_business_status,
    verify_admin_credentials,
)

st.set_page_config(
    page_title="Admin Moderation — LocalBiz Connect",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Admin")

st.markdown("## Administrator Business Approval & Moderation")
st.caption("Review new local shop registrations, approve genuine businesses, or suspend inappropriate listings.")

if not is_admin_configured():
    st.warning("Administrator credentials are not configured in this environment.")
    st.markdown(
        """
        To enable administrator login securely without exposing credentials in GitHub:
        1. Open **Streamlit Community Cloud → App Settings → Secrets** (or your local `.env` / `.streamlit/secrets.toml`).
        2. Add:
           ```toml
           ADMIN_USERNAME = "your-admin-username"
           ADMIN_PASSWORD = "your-strong-admin-password"
           ```
        3. Save Secrets and reload this page.
        """
    )
    render_footer()
    st.stop()

if not st.session_state.get("auth_admin"):
    with st.form("admin_login_form"):
        adm_user = st.text_input("Admin Username")
        adm_pass = st.text_input("Admin Password", type="password")
        if st.form_submit_button("Sign In as Administrator →", type="primary"):
            if verify_admin_credentials(adm_user, adm_pass):
                st.session_state["auth_admin"] = adm_user.strip()
                st.success("Administrator authenticated.")
                st.rerun()
            else:
                st.error("Invalid administrator credentials.")
    render_footer()
    st.stop()

# Authenticated Admin View
top_l, top_r = st.columns([3.5, 1.0])
with top_l:
    st.success(f"Signed in as Administrator (`{st.session_state['auth_admin']}`)")
with top_r:
    if st.button("🚪 Admin Log Out", use_container_width=True):
        st.session_state.pop("auth_admin", None)
        st.rerun()

summary = get_admin_summary(conn=conn)
k1, k2, k3, k4, k5 = st.columns(5)
for col, lbl, val in [
    (k1, "Pending Review", summary["pending"]),
    (k2, "Approved & Live", summary["approved"]),
    (k3, "Suspended", summary["suspended"]),
    (k4, "Rejected", summary["rejected"]),
    (k5, "Registered Owners", summary["total_owners"]),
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

st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

status_filter = st.selectbox(
    "Filter Businesses by Status",
    options=["All", "pending", "approved", "suspended", "rejected"],
)

listings = list_businesses_for_admin(status_filter=status_filter, conn=conn)
if not listings:
    st.info(f"No real registered businesses with status '{status_filter}'.")
else:
    for biz in listings:
        bid = int(biz["business_id"])
        st_val = str(biz["status"])
        badge_map = {
            "pending": "lb-badge-amber",
            "approved": "lb-badge-green",
            "suspended": "lb-badge-neutral",
            "rejected": "lb-badge-neutral",
        }
        with st.container(border=True):
            c_info, c_actions = st.columns([2.6, 1.4])
            with c_info:
                st.markdown(
                    f"**{html.escape(biz['name'])}** "
                    f"<span class='lb-badge {badge_map.get(st_val, 'lb-badge-neutral')}'>{st_val.upper()}</span> "
                    f"<span class='lb-badge lb-badge-green'>{html.escape(biz['category'])}</span> "
                    f"<span class='lb-badge lb-badge-neutral'>{html.escape(biz['neighbourhood'])}</span>",
                    unsafe_allow_html=True,
                )
                st.caption(
                    f"Owner: {biz.get('owner_name') or 'N/A'} ({biz.get('owner_email') or 'N/A'}, "
                    f"{biz.get('owner_phone') or 'N/A'}) • Registered: {biz['created_at']}"
                )
                st.write(biz.get("description") or "No description.")
                st.caption(
                    f"Products: {biz['product_count']} • Offers: {biz['offer_count']} • "
                    f"Enquiries: {biz['enquiry_count']} • Address: {biz.get('address') or 'N/A'}"
                )
                if biz.get("rejection_reason"):
                    st.caption(f"Moderation note: {biz['rejection_reason']}")

            with c_actions:
                note = st.text_input(
                    "Note / Reason (optional)",
                    key=f"adm_reason_{bid}",
                    placeholder="Reason if rejecting/suspending...",
                )
                b1, b2 = st.columns(2)
                with b1:
                    if st_val != "approved":
                        if st.button("✅ Approve", key=f"adm_app_{bid}", type="primary", use_container_width=True):
                            set_business_status(bid, "approved", conn=conn)
                            st.success(f"Approved '{biz['name']}'.")
                            st.rerun()
                    else:
                        if st.button("⛔ Suspend", key=f"adm_susp_{bid}", use_container_width=True):
                            set_business_status(bid, "suspended", reason=note, conn=conn)
                            st.warning(f"Suspended '{biz['name']}'.")
                            st.rerun()
                with b2:
                    if st_val == "pending":
                        if st.button("❌ Reject", key=f"adm_rej_{bid}", use_container_width=True):
                            set_business_status(bid, "rejected", reason=note, conn=conn)
                            st.info(f"Rejected '{biz['name']}'.")
                            st.rerun()
                    elif st_val in ("rejected", "suspended"):
                        if st.button("🔄 Re-Approve", key=f"adm_reapp_{bid}", use_container_width=True):
                            set_business_status(bid, "approved", conn=conn)
                            st.success(f"Re-approved '{biz['name']}'.")
                            st.rerun()

render_footer()
