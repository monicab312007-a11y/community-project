"""LocalBiz Connect — Home / Interactive Landing Page (Module A)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.hero_3d import render_hero_3d
from components.nav import render_footer, render_topbar
from components.shop_card import render_offer_card, render_shop_card
from db.connection import get_db
from db.seed_data import seed_demo_data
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

# Hero headline & 3D Neighbourhood Showcase
st.markdown(
    """
    <div class="lb-hero-banner">
      <div style="display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:12px;">
        <div style="max-width:740px;">
          <span class="lb-badge lb-badge-green">Neighbourhood Digital Storefronts</span>
          <span class="lb-badge lb-badge-amber">Live Customer Analytics</span>
          <h1 style="margin:8px 0 8px 0;font-size:2.1rem;line-height:1.18;">
            Help nearby customers discover local shops — and help owners see what works.
          </h1>
          <p style="margin:0;color:#4B5563;font-size:1.02rem;line-height:1.5;">
            LocalBiz Connect gives small neighbourhood businesses a digital storefront, live promotional offers,
            real interaction tracking, and explainable promotional recommendations — zero login required.
          </p>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

cta_col1, cta_col2, cta_col3 = st.columns(3)
with cta_col1:
    if st.button("🔎 Explore Nearby Shops", type="primary", use_container_width=True):
        st.switch_page("pages/1_Discover.py")
with cta_col2:
    if st.button("🛠️ Try Business Workspace", use_container_width=True):
        st.switch_page("pages/3_Demo_Workspace.py")
with cta_col3:
    if st.button("📊 Open Analytics Dashboard", use_container_width=True):
        st.switch_page("pages/4_Dashboard.py")

hero_hdr1, hero_hdr2 = st.columns([3.5, 1.2])
with hero_hdr2:
    force_static = st.toggle("2D Fallback Mode", value=False, help="Preview the static reduced-motion hero")

render_hero_3d(force_static=force_static)

# Live snapshot metrics from real SQLite data
summary = get_analytics_summary(conn=conn)
businesses = list_businesses(conn=conn)

st.markdown("### Neighbourhood Pulse")
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        f"""
        <div class="lb-kpi">
          <div class="lb-kpi-label">Participating Shops</div>
          <div class="lb-kpi-value">{summary['total_shops']}</div>
          <div class="lb-kpi-sub">Digital storefronts live</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f"""
        <div class="lb-kpi">
          <div class="lb-kpi-label">Catalogue Products</div>
          <div class="lb-kpi-value">{summary['total_products']}</div>
          <div class="lb-kpi-sub">Browsable neighbourhood items</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f"""
        <div class="lb-kpi">
          <div class="lb-kpi-label">Active Offers</div>
          <div class="lb-kpi-value">{summary['active_offers']}</div>
          <div class="lb-kpi-sub">Ongoing local promotions</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        f"""
        <div class="lb-kpi">
          <div class="lb-kpi-label">Tracked Interactions</div>
          <div class="lb-kpi-value">{summary['total_events']}</div>
          <div class="lb-kpi-sub">{summary['live_events']} live • {summary['seed_events']} baseline</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

if not businesses:
    st.warning("No businesses found in the database yet.")
    if st.button("Reload Demo Data", type="primary"):
        seed_demo_data(conn, force=True)
        st.rerun()
else:
    st.markdown("### Featured Local Shops")
    featured_shops = businesses[:3]
    shop_cols = st.columns(3)
    for col, biz in zip(shop_cols, featured_shops):
        with col:
            render_shop_card(biz)
            if st.button(
                f"Visit {biz['name']}",
                key=f"home_visit_{biz['business_id']}",
                use_container_width=True,
            ):
                st.session_state["selected_business_id"] = biz["business_id"]
                st.switch_page("pages/2_Shop_Profile.py")

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    st.markdown("### Active Neighbourhood Offers")
    featured_offers = list_featured_offers(limit=3, conn=conn)
    if not featured_offers:
        st.info("No active offers right now. Add one in the Demo Business Workspace!")
    else:
        off_cols = st.columns(3)
        for col, offer in zip(off_cols, featured_offers):
            with col:
                render_offer_card(offer)
                if st.button(
                    "Explore Offer & Shop →",
                    key=f"home_offer_{offer['offer_id']}",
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

render_footer()
