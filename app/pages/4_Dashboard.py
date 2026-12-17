"""Module G — Business Analytics Dashboard (Pandas + Plotly)."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.nav import render_footer, render_topbar
from db.connection import get_db
from services.analytics import get_analytics_summary, get_popular_products
from services.businesses import list_businesses

st.set_page_config(
    page_title="Analytics Dashboard — LocalBiz Connect",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Analytics")

st.markdown("## Market & Customer Analytics Dashboard")
st.caption(
    "Computed live via Pandas & Plotly directly from SQLite `analytics_events` and `enquiries`. "
    "Demo baseline events are distinguished from live session actions."
)

businesses = list_businesses(conn=conn)
biz_choices = {None: "All Participating Shops"}
for b in businesses:
    biz_choices[b["business_id"]] = f"{b['name']} ({b['neighbourhood']})"

f1, f2, f3 = st.columns([2, 1, 1])
with f1:
    selected_biz = st.selectbox(
        "Filter by Business",
        options=list(biz_choices.keys()),
        format_func=lambda k: biz_choices[k],
    )
with f2:
    date_from = st.date_input("From Date", value=date.today() - timedelta(days=30))
with f3:
    date_to = st.date_input("To Date", value=date.today())

if date_to < date_from:
    st.error("'To Date' must be on or after 'From Date'.")
    render_footer()
    st.stop()

summary = get_analytics_summary(
    date_from=date_from,
    date_to=date_to,
    business_id=selected_biz,
    conn=conn,
)
popular_df = get_popular_products(
    limit=10,
    date_from=date_from,
    date_to=date_to,
    business_id=selected_biz,
    conn=conn,
)

# Summary KPIs
k1, k2, k3, k4, k5 = st.columns(5)
kpis = [
    (k1, "Participating Shops", summary["total_shops"], "Registered storefronts"),
    (k2, "Products Listed", summary["total_products"], "In selected scope"),
    (k3, "Total Views", summary["total_views"], f"{summary['shop_views']} shop • {summary['product_views']} product"),
    (k4, "Offer Interactions", summary["offer_interactions"], f"{summary['active_offers']} active offers"),
    (k5, "Enquiries Saved", summary["total_enquiries"], f"{summary['live_events']} live events total"),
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
    st.info("No activity yet for this shop or date range. Browse a Shop Profile or adjust the date filter.")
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
        st.markdown("#### Demo Baseline vs. Live Session Activity")
        src_df = summary["events_by_source"]
        fig_src = px.bar(
            src_df,
            x="event_date",
            y="count",
            color="origin",
            barmode="stack",
            color_discrete_map={
                "Demo Baseline": "#94A3B8",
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

    st.markdown("#### Shop-Wise Engagement Breakdown (SQLite Verified)")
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

    with st.expander("Inspect Raw Recorded Events & Database Totals"):
        st.write(
            f"Recorded rows in `analytics_events` for current filter: **{summary['total_events']}** "
            f"(Demo Baseline: **{summary['seed_events']}**, Live Session: **{summary['live_events']}**)."
        )
        raw_df = summary["raw_events"][
            ["event_id", "occurred_at", "event_type", "business_name", "origin"]
        ].sort_values("event_id", ascending=False)
        st.dataframe(raw_df.head(50), use_container_width=True, hide_index=True)

render_footer()
