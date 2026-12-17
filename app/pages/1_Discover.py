"""Module B — Open Customer Discovery (Real Community Marketplace + Separate Sample Preview)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.nav import render_footer, render_topbar
from components.shop_card import render_shop_card
from db.connection import get_db
from services.businesses import list_businesses, list_categories, list_neighbourhoods

st.set_page_config(
    page_title="Discover Local Shops — LocalBiz Connect",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Discover")

st.markdown("## Discover Local Businesses")
st.caption(
    "Open browsing for customers — no account required. Explore verified community businesses, "
    "or preview the separate Sample Demo Showcase."
)

tab_live, tab_sample = st.tabs(
    ["🏪 Verified Community Marketplace", "🧪 Sample Demo Showcase (Fictional Preview)"]
)

with tab_live:
    categories = ["All"] + list_categories(include_seed=False, conn=conn)
    neighbourhoods = ["All"] + list_neighbourhoods(include_seed=False, conn=conn)

    if "discover_q" not in st.session_state:
        st.session_state["discover_q"] = ""
    if "discover_cat" not in st.session_state:
        st.session_state["discover_cat"] = "All"
    if "discover_hood" not in st.session_state:
        st.session_state["discover_hood"] = "All"

    def _clear_discover_filters() -> None:
        st.session_state["discover_q"] = ""
        st.session_state["discover_cat"] = "All"
        st.session_state["discover_hood"] = "All"

    f1, f2, f3, f4 = st.columns([2.2, 1.3, 1.3, 0.8])
    with f1:
        search_q = st.text_input(
            "Search shop or product",
            key="discover_q",
            placeholder="e.g. bakery, coffee, electronics, Yelahanka...",
        )
    with f2:
        selected_cat = st.selectbox("Category", options=categories, key="discover_cat")
    with f3:
        selected_hood = st.selectbox("Location / Neighbourhood", options=neighbourhoods, key="discover_hood")
    with f4:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        st.button("Clear", use_container_width=True, on_click=_clear_discover_filters)

    all_real = list_businesses(include_seed=False, conn=conn)
    results = list_businesses(
        category=selected_cat,
        neighbourhood=selected_hood,
        q=search_q,
        include_seed=False,
        conn=conn,
    )

    if not all_real:
        st.markdown(
            """
            <div class="lb-glass-card">
              <h4 style="margin:0 0 8px 0;color:#2F6F4E;">Welcome! No registered community businesses are live yet.</h4>
              <p style="margin:0;color:#4B5563;font-size:0.95rem;line-height:1.5;">
                We keep the live marketplace strictly for real, administrator-approved local shops — no fictional
                entries are mixed in here. Local business owners can register right now, and once approved by
                the administrator, their storefront appears here for nearby customers!
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c_reg, c_log = st.columns([1.4, 1.4])
        with c_reg:
            if st.button("📝 Register Your Business →", type="primary", use_container_width=True):
                st.switch_page("pages/6_Register_Business.py")
        with c_log:
            if st.button("🔐 Owner Login", use_container_width=True):
                st.switch_page("pages/3_Owner_Portal.py")
    else:
        st.markdown(f"**{len(results)}** verified local shop(s) found")
        if not results:
            st.info("No registered shops match these search filters.")
            st.button("Reset All Filters", type="primary", on_click=_clear_discover_filters)
        else:
            for row_start in range(0, len(results), 3):
                cols = st.columns(3)
                for col, biz in zip(cols, results[row_start : row_start + 3]):
                    with col:
                        render_shop_card(biz)
                        if st.button(
                            "Open Shop Profile →",
                            key=f"disc_real_open_{biz['business_id']}",
                            type="primary",
                            use_container_width=True,
                        ):
                            st.session_state["selected_business_id"] = biz["business_id"]
                            st.switch_page("pages/2_Shop_Profile.py")
                st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

with tab_sample:
    st.info(
        "Sample Demo Showcase: These fictional businesses illustrate how storefronts, products, offers, "
        "and analytics work while real local shops are onboarding."
    )
    sample_cats = ["All"] + list_categories(seed_only=True, conn=conn)
    sample_hoods = ["All"] + list_neighbourhoods(seed_only=True, conn=conn)

    s1, s2, s3 = st.columns([2.2, 1.3, 1.3])
    with s1:
        sq = st.text_input("Search sample shops", key="sample_discover_q", placeholder="e.g. coffee, charger...")
    with s2:
        scat = st.selectbox("Sample Category", options=sample_cats, key="sample_discover_cat")
    with s3:
        shood = st.selectbox("Sample Neighbourhood", options=sample_hoods, key="sample_discover_hood")

    sample_results = list_businesses(
        category=scat,
        neighbourhood=shood,
        q=sq,
        seed_only=True,
        conn=conn,
    )
    st.markdown(f"**{len(sample_results)}** sample demo shop(s)")
    if not sample_results:
        st.info("No sample shops match those filters.")
    else:
        for row_start in range(0, len(sample_results), 3):
            cols = st.columns(3)
            for col, biz in zip(cols, sample_results[row_start : row_start + 3]):
                with col:
                    render_shop_card(biz)
                    if st.button(
                        "Preview Sample Shop →",
                        key=f"disc_sample_open_{biz['business_id']}",
                        use_container_width=True,
                    ):
                        st.session_state["selected_business_id"] = biz["business_id"]
                        st.switch_page("pages/2_Shop_Profile.py")
            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

render_footer()
