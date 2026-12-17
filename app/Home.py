"""LocalBiz Connect — Home / Interactive 3D Landing Page (Module A)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.hero_3d import render_hero_3d
from components.nav import get_logged_in_owner, render_footer, render_topbar
from components.shop_card import render_offer_card, render_shop_card
from db.connection import get_db
from services.analytics import get_analytics_summary
from services.businesses import list_businesses
from services.events import record_offer_interaction
from services.offers import list_featured_offers

st.set_page_config(
    page_title="LocalBiz Connect — Local Business Promotion & Analytics",
    page_icon="🏪",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Home")
owner = get_logged_in_owner()

# Preserved Hero Banner & 3D Neighbourhood Showcase
st.markdown(
    """
    <div class="lb-hero-banner">
      <div style="display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:12px;">
        <div style="max-width:780px;">
          <span class="lb-badge lb-badge-green">Neighbourhood Digital Storefronts</span>
          <span class="lb-badge lb-badge-amber">Real Business Owner Accounts &amp; Analytics</span>
          <h1 style="margin:8px 0 8px 0;font-size:2.1rem;line-height:1.18;">
            Help nearby customers discover local shops — and help owners grow with real insights.
          </h1>
          <p style="margin:0;color:#4B5563;font-size:1.02rem;line-height:1.5;">
            Customers browse freely with zero login. Local business owners register their own shops,
            manage products &amp; offers securely, track genuine customer interest, and get explainable promotional picks.
          </p>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

cta_col1, cta_col2, cta_col3 = st.columns(3)
with cta_col1:
    if st.button("🔎 Explore Local Shops", type="primary", use_container_width=True):
        st.switch_page("pages/1_Discover.py")
with cta_col2:
    if st.button("📝 Register Your Business", use_container_width=True):
        st.switch_page("pages/6_Register_Business.py")
with cta_col3:
    owner_btn_lbl = "🏪 My Owner Dashboard" if owner else "🔐 Owner Login"
    if st.button(owner_btn_lbl, use_container_width=True):
        st.switch_page("pages/3_Owner_Portal.py")

hero_hdr1, hero_hdr2 = st.columns([3.5, 1.2])
with hero_hdr2:
    force_static = st.toggle("2D Fallback Mode", value=False, help="Preview the static reduced-motion hero")

render_hero_3d(force_static=force_static)

# Live Community Marketplace Snapshot (strictly real approved businesses & real events)
real_summary = get_analytics_summary(scope="real", conn=conn)
real_businesses = list_businesses(include_seed=False, conn=conn)
real_offers = list_featured_offers(limit=3, seed_only=False, conn=conn)

st.markdown("### Live Community Marketplace Pulse")
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        f"""
        <div class="lb-kpi">
          <div class="lb-kpi-label">Verified Local Shops</div>
          <div class="lb-kpi-value">{real_summary['total_shops']}</div>
          <div class="lb-kpi-sub">Approved community businesses</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f"""
        <div class="lb-kpi">
          <div class="lb-kpi-label">Live Products</div>
          <div class="lb-kpi-value">{real_summary['total_products']}</div>
          <div class="lb-kpi-sub">From real local shops</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f"""
        <div class="lb-kpi">
          <div class="lb-kpi-label">Live Active Offers</div>
          <div class="lb-kpi-value">{real_summary['active_offers']}</div>
          <div class="lb-kpi-sub">Community deals running now</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        f"""
        <div class="lb-kpi">
          <div class="lb-kpi-label">Customer Interactions</div>
          <div class="lb-kpi-value">{real_summary['total_events']}</div>
          <div class="lb-kpi-sub">{real_summary['total_enquiries']} enquiries saved</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

st.markdown("### Verified Local Businesses")
if not real_businesses:
    st.markdown(
        """
        <div class="lb-glass-card">
          <h4 style="margin:0 0 6px 0;color:#2F6F4E;">No approved local shops listed yet — be the first!</h4>
          <p style="margin:0;color:#4B5563;font-size:0.95rem;">
            LocalBiz Connect only lists genuine, administrator-approved neighbourhood businesses here.
            Own a local shop, bakery, bookstore, repair store, or home business? Register in under 2 minutes
            to launch your digital storefront and customer analytics dashboard.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    e1, e2 = st.columns([1.4, 2.6])
    with e1:
        if st.button("📝 Register Your Business Now →", type="primary", use_container_width=True):
            st.switch_page("pages/6_Register_Business.py")
else:
    featured_shops = real_businesses[:3]
    shop_cols = st.columns(len(featured_shops))
    for col, biz in zip(shop_cols, featured_shops):
        with col:
            render_shop_card(biz)
            if st.button(
                f"Visit {biz['name']}",
                key=f"home_real_visit_{biz['business_id']}",
                use_container_width=True,
            ):
                st.session_state["selected_business_id"] = biz["business_id"]
                st.switch_page("pages/2_Shop_Profile.py")

    if real_offers:
        st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
        st.markdown("### Live Community Offers")
        off_cols = st.columns(len(real_offers))
        for col, offer in zip(off_cols, real_offers):
            with col:
                render_offer_card(offer)
                if st.button(
                    "Explore Offer & Shop →",
                    key=f"home_real_offer_{offer['offer_id']}",
                    use_container_width=True,
                ):
                    record_offer_interaction(
                        offer["offer_id"],
                        interaction_type="landing_offer_click",
                        source="live",
                        conn=conn,
                    )
                    st.session_state["selected_business_id"] = offer["business_id"]
                    st.switch_page("pages/2_Shop_Profile.py")

# Clearly Separated Sample Demo Showcase
st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
with st.expander("🧪 Sample Demo Showcase (Fictional Preview Shops — Separate from Live Marketplace)", expanded=False):
    st.caption(
        "These 6 fictional sample shops are provided solely for platform demonstration and never mix with "
        "real registered community businesses."
    )
    sample_shops = list_businesses(seed_only=True, conn=conn)
    if not sample_shops:
        st.info("No sample showcase shops loaded.")
    else:
        s_cols = st.columns(3)
        for col, biz in zip(s_cols, sample_shops[:3]):
            with col:
                render_shop_card(biz)
                if st.button(
                    f"Preview {biz['name']}",
                    key=f"home_sample_visit_{biz['business_id']}",
                    use_container_width=True,
                ):
                    st.session_state["selected_business_id"] = biz["business_id"]
                    st.switch_page("pages/2_Shop_Profile.py")

render_footer()
