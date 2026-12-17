"""Module H — Smart Promotional Recommendations (Explainable Rule Engine)."""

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
from services.businesses import list_businesses
from services.recommendations import get_recommendations_report

st.set_page_config(
    page_title="Smart Recommendations — LocalBiz Connect",
    page_icon="💡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Smart Picks")

st.markdown("## Smart Promotional Recommendations")
st.caption(
    "Transparent, rule-based promotional guidance computed from real views, enquiries, and offer activity — "
    "no black-box AI or external API key required."
)

businesses = list_businesses(conn=conn)
if not businesses:
    st.warning("No businesses found. Visit Home to load demo shops.")
    render_footer()
    st.stop()

biz_map = {b["business_id"]: f"{b['name']} ({b['category']} • {b['neighbourhood']})" for b in businesses}
biz_ids = list(biz_map.keys())
default_id = st.session_state.get("selected_business_id", biz_ids[0])
if default_id not in biz_map:
    default_id = biz_ids[0]

c1, c2 = st.columns([3, 1])
with c1:
    chosen_id = st.selectbox(
        "Select Business for Promotional Analysis",
        options=biz_ids,
        index=biz_ids.index(default_id),
        format_func=lambda bid: biz_map[bid],
    )
with c2:
    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    if st.button("Apply in Demo Workspace →", type="primary", use_container_width=True):
        st.session_state["workspace_business_id"] = chosen_id
        st.switch_page("pages/3_Demo_Workspace.py")

report = get_recommendations_report(chosen_id, conn=conn)

st.markdown(
    f"**Analysed Activity:** {report['total_events']} recorded interaction(s) for "
    f"**{report['business']['name']}**."
)

if report["status"] == "insufficient_data":
    st.info(
        f"Not enough activity yet to suggest anything reliable ({report['total_events']} of "
        f"{report['min_required']} minimum recorded interactions). Open the Shop Profile and browse "
        "products or submit an enquiry to unlock tailored recommendations."
    )
    if st.button("Open Shop Profile to Generate Activity"):
        st.session_state["selected_business_id"] = chosen_id
        st.switch_page("pages/2_Shop_Profile.py")
else:
    recs = report["recommendations"]
    for idx, rec in enumerate(recs):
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
              <p style="margin:0;color:#374151;font-size:0.94rem;line-height:1.5;">
                <strong>Recommended Action:</strong> {html.escape(rec['action'])}
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander(f"Why am I seeing this? ({rec['rule_name']})", expanded=(idx == 0)):
            st.write(rec["explanation"])
            st.json(rec["metrics"])

render_footer()
