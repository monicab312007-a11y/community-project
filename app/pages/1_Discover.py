"""Module B — Local Business Discovery (Search & Filter)."""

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
st.caption("Search participating neighbourhood stores by name, product, category, or area.")

categories = ["All"] + list_categories(conn=conn)
neighbourhoods = ["All"] + list_neighbourhoods(conn=conn)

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
        placeholder="e.g. coffee, charger, millet, Yelahanka...",
    )
with f2:
    selected_cat = st.selectbox("Category", options=categories, key="discover_cat")
with f3:
    selected_hood = st.selectbox("Neighbourhood", options=neighbourhoods, key="discover_hood")
with f4:
    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    st.button("Clear", use_container_width=True, on_click=_clear_discover_filters)

results = list_businesses(
    category=selected_cat,
    neighbourhood=selected_hood,
    q=search_q,
    conn=conn,
)

st.markdown(f"**{len(results)}** shop(s) found")

if not results:
    st.info("No shops match these filters.")
    st.button("Reset All Filters", type="primary", on_click=_clear_discover_filters)
else:
    for row_start in range(0, len(results), 3):
        cols = st.columns(3)
        for col, biz in zip(cols, results[row_start : row_start + 3]):
            with col:
                render_shop_card(biz)
                if st.button(
                    "Open Shop Profile →",
                    key=f"disc_open_{biz['business_id']}",
                    type="primary",
                    use_container_width=True,
                ):
                    st.session_state["selected_business_id"] = biz["business_id"]
                    st.switch_page("pages/2_Shop_Profile.py")
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

render_footer()
