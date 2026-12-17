"""Module H — Smart Promotional Recommendations (Owner-Scoped + Sample Preview)."""

from __future__ import annotations

import html
import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.nav import get_logged_in_owner, render_footer, render_topbar
from db.connection import get_db
from services.businesses import list_businesses, list_owner_businesses
from services.recommendations import get_recommendations_report

st.set_page_config(
    page_title="Smart Recommendations — LocalBiz Connect",
    page_icon="💡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

conn = get_db()
render_topbar("Smart Picks")
owner = get_logged_in_owner()

st.markdown("## Smart Promotional Recommendations")
st.caption(
    "Transparent, rule-based promotional guidance computed from real views, enquiries, and offer activity — "
    "no black-box AI or external API key required."
)

if owner:
    scope_opts = ["My Registered Business (Private)", "Sample Demo Showcase (Preview)"]
else:
    scope_opts = ["Verified Local Businesses", "Sample Demo Showcase (Preview)"]

mode = st.radio("Recommendation Scope", options=scope_opts, horizontal=True)

chosen_id: int | None = None
owner_id_arg: int | None = None

if mode == "My Registered Business (Private)" and owner:
    owner_id_arg = int(owner["user_id"])
    owned = list_owner_businesses(owner_id_arg, conn=conn)
    if not owned:
        st.info("No business found under your account.")
        render_footer()
        st.stop()
    chosen_id = int(owned[0]["business_id"])
elif mode == "Verified Local Businesses":
    real_shops = list_businesses(include_seed=False, conn=conn)
    if not real_shops:
        st.info(
            "No verified local businesses are approved yet. Once a business is approved and receives "
            "customer visits, its promotional recommendations appear here. Switch to "
            "'Sample Demo Showcase (Preview)' above to test how recommendations work."
        )
        render_footer()
        st.stop()
    biz_map = {b["business_id"]: f"{b['name']} ({b['category']} • {b['neighbourhood']})" for b in real_shops}
    biz_ids = list(biz_map.keys())
    default_id = st.session_state.get("selected_business_id", biz_ids[0])
    if default_id not in biz_map:
        default_id = biz_ids[0]
    chosen_id = st.selectbox(
        "Select Verified Business",
        options=biz_ids,
        index=biz_ids.index(default_id),
        format_func=lambda bid: biz_map[bid],
    )
else:
    sample_shops = list_businesses(seed_only=True, conn=conn)
    if not sample_shops:
        st.info("No sample showcase shops available.")
        render_footer()
        st.stop()
    biz_map = {b["business_id"]: f"{b['name']} ({b['category']} • {b['neighbourhood']})" for b in sample_shops}
    biz_ids = list(biz_map.keys())
    chosen_id = st.selectbox(
        "Select Sample Shop (Preview)",
        options=biz_ids,
        format_func=lambda bid: biz_map[bid],
    )

assert chosen_id is not None
report = get_recommendations_report(chosen_id, owner_id=owner_id_arg, conn=conn)

st.markdown(
    f"**Analysed Activity:** {report['total_events']} recorded interaction(s) for "
    f"**{report['business']['name']}**."
)

if report["status"] == "insufficient_data":
    st.info(
        f"Not enough real customer activity yet to suggest reliable promotions ({report['total_events']} of "
        f"{report['min_required']} minimum recorded interactions). As customers browse the Shop Profile "
        "or submit enquiries, tailored suggestions will appear here automatically."
    )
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
