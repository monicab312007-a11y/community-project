"""Real Business Owner Registration Page."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.nav import get_logged_in_owner, render_footer, render_topbar
from db.connection import get_db
from services.auth import register_owner

st.set_page_config(
    page_title="Register Your Business — LocalBiz Connect",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Register Shop")

logged_owner = get_logged_in_owner()
if logged_owner:
    st.info(
        f"You are currently signed in as **{logged_owner['full_name']}** ({logged_owner['email']}). "
        "Go to **Owner Portal** to manage your shop, or sign out there to register a different owner account."
    )
    if st.button("Open My Owner Dashboard →", type="primary"):
        st.switch_page("pages/3_Owner_Portal.py")
    render_footer()
    st.stop()

st.markdown("## Register Your Local Business")
st.caption(
    "Create your own secure business owner account. Once submitted, an administrator reviews and approves "
    "your shop so nearby customers can discover your products and offers."
)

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

with st.form("owner_registration_form"):
    st.markdown("#### 1. Owner Account Details")
    o1, o2, o3 = st.columns(3)
    with o1:
        owner_name = st.text_input("Owner Full Name *", placeholder="e.g. Ramesh Gowda")
    with o2:
        owner_email = st.text_input("Owner Email *", placeholder="e.g. ramesh@shop.com")
    with o3:
        owner_phone = st.text_input("Owner Phone Number *", placeholder="e.g. +91 98450 12345")

    p1, p2 = st.columns(2)
    with p1:
        password = st.text_input(
            "Password (min 8 characters) *",
            type="password",
            placeholder="Create a strong password",
        )
    with p2:
        confirm_password = st.text_input(
            "Confirm Password *",
            type="password",
            placeholder="Re-enter your password",
        )

    st.markdown("---")
    st.markdown("#### 2. Business Storefront Details")
    b1, b2, b3 = st.columns(3)
    with b1:
        business_name = st.text_input("Business Name *", placeholder="e.g. Sri Lakshmi Organic Store")
    with b2:
        category = st.selectbox("Business Category *", options=CATEGORIES)
    with b3:
        neighbourhood = st.text_input("Location / Neighbourhood *", placeholder="e.g. Yelahanka New Town")

    address = st.text_input(
        "Shop Street Address",
        placeholder="e.g. #18, 4th Cross, Near CITNC Gate, Bengaluru 560064",
    )
    description = st.text_area(
        "Business Description *",
        placeholder="Describe what your shop offers, specialties, timings, or student/local services...",
        height=100,
    )

    c1, c2 = st.columns(2)
    with c1:
        contact_phone = st.text_input(
            "Public Business Phone (optional — defaults to owner phone)",
            placeholder="Leave blank to use owner phone",
        )
    with c2:
        contact_email = st.text_input(
            "Public Business Email (optional — defaults to owner email)",
            placeholder="Leave blank to use owner email",
        )

    submitted = st.form_submit_button("Create Owner Account & Submit Shop →", type="primary")

    if submitted:
        if password != confirm_password:
            st.error("Passwords do not match. Please check and try again.")
        else:
            try:
                created = register_owner(
                    owner_name=owner_name,
                    email=owner_email,
                    phone=owner_phone,
                    password=password,
                    business_name=business_name,
                    category=category,
                    neighbourhood=neighbourhood,
                    address=address,
                    description=description,
                    contact_phone=contact_phone,
                    contact_email=contact_email,
                    conn=conn,
                )
                st.session_state["registered_notice"] = created
                st.success(
                    f"Account created for **{created['full_name']}**! Your shop "
                    f"**{created['business_name']}** has been saved with status **Pending Approval**."
                )
                st.info(
                    "You can now log in to the **Owner Portal** to add your products and offers while "
                    "waiting for administrator approval."
                )
            except ValueError as exc:
                st.error(str(exc))

if st.session_state.get("registered_notice"):
    if st.button("Go to Owner Login →", type="primary"):
        st.switch_page("pages/3_Owner_Portal.py")

st.markdown("---")
st.markdown("Already have an owner account?")
if st.button("🔐 Log In to Existing Owner Account"):
    st.switch_page("pages/3_Owner_Portal.py")

render_footer()
