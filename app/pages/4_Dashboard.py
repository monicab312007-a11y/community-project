"""Module G — Market & Owner Analytics Dashboard (Pandas + Plotly)."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.nav import get_logged_in_owner, render_footer, render_topbar
from db.connection import get_db
from services.analytics import get_analytics_summary, get_popular_products
from services.businesses import list_businesses, list_owner_businesses

st.set_page_config(
    page_title="Analytics Dashboard — LocalBiz Connect",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Analytics")
owner = get_logged_in_owner()

st.markdown("## Market & Customer Analytics Dashboard")
st.caption(
    "Computed via Pandas & Plotly strictly from recorded database interactions. "
    "Real community activity is always kept separate from Sample Demo data."
)

# Scope selector: if an owner is logged in, default to their private business analytics!
if owner:
    view_options = [
        "My Registered Business (Private)",
        "Live Community Marketplace",
        "Sample Demo Showcase (Preview)",
    ]
else:
    view_options = [
        "Live Community Marketplace",
        "Sample Demo Showcase (Preview)",
    ]

selected_view = st.radio("Analytics Scope", options=view_options, horizontal=True)

owner_id_filter: int | None = None
selected_biz: int | None = None
scope = "real"

if selected_view == "My Registered Business (Private)" and owner:
    owner_id_filter = int(owner["user_id"])
    owned = list_owner_businesses(owner_id_filter, conn=conn)
    if not owned:
        st.info("No business registered under your account yet.")
        render_footer()
        st.stop()
    selected_biz = int(owned[0]["business_id"])
    scope = "real"
    st.info(f"Showing private analytics exclusively for **{owned[0]['name']}**.")
elif selected_view == "Sample Demo Showcase (Preview)":
    scope = "sample"
    sample_shops = list_businesses(seed_only=True, conn=conn)
    biz_choices = {None: "All Sample Demo Shops"}
    for b in sample_shops:
        biz_choices[b["business_id"]] = f"{b['name']} ({b['neighbourhood']})"
    selected_biz = st.selectbox(
        "Filter Sample Shop",
        options=list(biz_choices.keys()),
        format_func=lambda k: biz_choices[k],
    )
else:
    scope = "real"
    real_shops = list_businesses(include_seed=False, conn=conn)
    biz_choices = {None: "All Verified Local Shops"}
    for b in real_shops:
        biz_choices[b["business_id"]] = f"{b['name']} ({b['neighbourhood']})"
    selected_biz = st.selectbox(
        "Filter Verified Local Shop",
        options=list(biz_choices.keys()),
        format_func=lambda k: biz_choices[k],
    )

d1, d2 = st.columns(2)
with d1:
    date_from = st.date_input("From Date", value=date.today() - timedelta(days=30))
with d2:
    date_to = st.date_input("To Date", value=date.today())

if date_to < date_from:
    st.error("'To Date' must be on or after 'From Date'.")
    render_footer()
    st.stop()

summary = get_analytics_summary(
    date_from=date_from,
    date_to=date_to,
    business_id=selected_biz,
    owner_id=owner_id_filter,
    scope=scope,
    conn=conn,
)
popular_df = get_popular_products(
    limit=10,
    date_from=date_from,
    date_to=date_to,
    business_id=selected_biz,
    owner_id=owner_id_filter,
    scope=scope,
    conn=conn,
)

# Summary KPIs
k1, k2, k3, k4, k5 = st.columns(5)
kpis = [
    (k1, "Shops in Scope", summary["total_shops"], "Registered storefronts"),
    (k2, "Products Listed", summary["total_products"], "Active items"),
    (k3, "Total Views", summary["total_views"], f"{summary['shop_views']} shop • {summary['product_views']} product"),
    (k4, "Offer Interactions", summary["offer_interactions"], f"{summary['active_offers']} active offers"),
    (k5, "Enquiries Saved", summary["total_enquiries"], f"{summary['total_events']} tracked events"),
]
for col, lbl, val, sub in kpis:
    with col:
        st.markdown(
            f"""
            <div class="lb-kpi">
              <div class="lb-kpi-label">{lbl}</div>
              <div class="lb-kpi-value">{val}</div>
              <div class="lb-kpi-sub">{sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

if summary["total_events"] == 0:
    if scope == "real":
        st.info(
            "No real customer interactions recorded in this scope yet. Once approved businesses are visited "
            "or enquired about, live charts and breakdowns appear here automatically. You can also inspect "
            "'Sample Demo Showcase (Preview)' above to see how charts look with historical activity."
        )
    else:
        st.info("No activity recorded in this date range.")
else:
    c_left, c_right = st.columns(2)

    with c_left:
        st.markdown("#### Engagement Trend Over Time")
        trend_df = summary["events_over_time"]
        fig_trend = px.area(
            trend_df,
            x="event_date",
            y="count",
            color="event_type",
            markers=True,
            color_discrete_map={
                "shop_view": "#2F6F4E",
                "product_view": "#5FA37C",
                "offer_interaction": "#E8A33D",
                "enquiry_submitted": "#1D4ED8",
            },
            labels={"event_date": "Date", "count": "Events", "event_type": "Event Type"},
        )
        fig_trend.update_layout(
            margin=dict(l=10, r=10, t=40, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.6)",
            height=350,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text=""),
        )
        st.plotly_chart(fig_trend, use_container_width=True)

    with c_right:
        st.markdown("#### Activity Source Breakdown")
        src_df = summary["events_by_source"]
        fig_src = px.bar(
            src_df,
            x="event_date",
            y="count",
            color="origin",
            barmode="stack",
            color_discrete_map={
                "Sample Baseline": "#94A3B8",
                "Sample Preview": "#CBD5E1",
                "Live Session": "#2F6F4E",
            },
            labels={"event_date": "Date", "count": "Recorded Events", "origin": "Activity Origin"},
        )
        fig_src.update_layout(
            margin=dict(l=10, r=10, t=40, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.6)",
            height=350,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text=""),
        )
        st.plotly_chart(fig_src, use_container_width=True)

    c_bot1, c_bot2 = st.columns(2)

    with c_bot1:
        st.markdown("#### Popular Products (Views & Enquiries)")
        if popular_df.empty:
            st.info("No product-level interactions recorded in this range.")
        else:
            fig_pop = px.bar(
                popular_df.sort_values("total_interactions", ascending=True),
                x="total_interactions",
                y="product_name",
                color="business_name",
                orientation="h",
                hover_data=["views", "offer_clicks", "enquiries", "price"],
                labels={
                    "total_interactions": "Total Interactions",
                    "product_name": "Product",
                    "business_name": "Shop",
                },
            )
            fig_pop.update_layout(
                margin=dict(l=10, r=10, t=45, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(255,255,255,0.6)",
                height=380,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text=""),
            )
            st.plotly_chart(fig_pop, use_container_width=True)

    with c_bot2:
        st.markdown("#### Category-Wise Customer Interest")
        cat_df = summary["category_interest"]
        fig_cat = px.bar(
            cat_df,
            x="category",
            y="count",
            color="event_type",
            barmode="group",
            color_discrete_map={
                "shop_view": "#2F6F4E",
                "product_view": "#5FA37C",
                "offer_interaction": "#E8A33D",
                "enquiry_submitted": "#1D4ED8",
            },
            labels={"category": "Business Category", "count": "Interactions", "event_type": "Type"},
        )
        fig_cat.update_layout(
            margin=dict(l=10, r=10, t=45, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.6)",
            height=380,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text=""),
        )
        st.plotly_chart(fig_cat, use_container_width=True)

    st.markdown("#### Shop-Wise Engagement Breakdown")
    breakdown = summary["business_breakdown"]
    st.dataframe(
        breakdown[
            [
                "business_name",
                "category",
                "neighbourhood",
                "shop_view",
                "product_view",
                "offer_interaction",
                "enquiry_submitted",
                "total_engagement",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

render_footer()
