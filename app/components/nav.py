"""Shared navigation, CSS theme injection, session helpers, and footer."""

from __future__ import annotations

import base64
import html
import sys
from pathlib import Path
from typing import Any

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from db.connection import get_db

ASSETS_DIR = APP_DIR / "assets"
CSS_PATH = ASSETS_DIR / "theme.css"
LOGO_PATH = ASSETS_DIR / "logo.svg"


def inject_theme() -> None:
    """Inject the LocalBiz Connect design system CSS once per page render."""
    if CSS_PATH.exists():
        css = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _logo_data_uri() -> str:
    if not LOGO_PATH.exists():
        return ""
    raw = LOGO_PATH.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def get_logged_in_owner() -> dict[str, Any] | None:
    """Return the currently logged-in business owner session dict, or None."""
    owner = st.session_state.get("auth_owner")
    return owner if isinstance(owner, dict) and owner.get("user_id") else None


def logout_owner() -> None:
    """Clear the business owner session state cleanly."""
    st.session_state.pop("auth_owner", None)


def render_topbar(active_page: str = "Home") -> None:
    """Render the shared LocalBiz Connect header and responsive page-link navigation."""
    inject_theme()
    logo_uri = _logo_data_uri()
    logo_html = (
        f'<img src="{logo_uri}" alt="LocalBiz Connect logo" width="38" height="38" '
        'style="border-radius:10px;display:block;" />'
        if logo_uri
        else ""
    )

    owner = get_logged_in_owner()
    if owner:
        status_pill = (
            f"Signed in: {html.escape(str(owner['full_name']))} • Owner Portal"
        )
    else:
        status_pill = "Community Marketplace • Open Customer Discovery"

    st.markdown(
        f"""
        <div class="lb-topbar">
          <div class="lb-brand-wrap">
            {logo_html}
            <div>
              <div class="lb-brand-title">LocalBiz Connect</div>
              <div class="lb-brand-sub">Local Business Promotion &amp; Market Analytics Portal</div>
            </div>
          </div>
          <div class="lb-prototype-pill">{status_pill}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    pages = [
        ("Home.py", "Home", "🏠"),
        ("pages/1_Discover.py", "Discover", "🔎"),
        ("pages/2_Shop_Profile.py", "Shop Profile", "🏪"),
        ("pages/6_Register_Business.py", "Register Shop", "📝"),
        ("pages/3_Owner_Portal.py", "Owner Portal", "🔐"),
        ("pages/4_Dashboard.py", "Analytics", "📊"),
        ("pages/5_Recommendations.py", "Smart Picks", "💡"),
        ("pages/7_Admin.py", "Admin", "🛡️"),
    ]
    row1_cols = st.columns(4)
    for col, (target, label, icon) in zip(row1_cols, pages[:4]):
        with col:
            st.page_link(
                target,
                label=label,
                icon=icon,
                use_container_width=True,
                disabled=(label == active_page),
            )
    row2_cols = st.columns(4)
    for col, (target, label, icon) in zip(row2_cols, pages[4:]):
        with col:
            st.page_link(
                target,
                label=label,
                icon=icon,
                use_container_width=True,
                disabled=(label == active_page),
            )


def render_footer() -> None:
    """Render the community platform footer with storage mode indicator (no secrets exposed)."""
    db = get_db()
    storage_note = (
        "Persistent Cloud Database (PostgreSQL)"
        if db.is_persistent_cloud
        else "Local SQLite Storage (configure DATABASE_URL for persistent cloud storage)"
    )
    st.markdown(
        f"""
        <div class="lb-footer">
          <div>
            <strong>LocalBiz Connect Community Platform</strong> — Open browsing for customers,
            authenticated dashboards for local business owners • {html.escape(storage_note)}
          </div>
          <div>
            Team: Monica B, Gnana Jyothi P, Nandini • Guide: Dr. S J Sugumar • CITNC Bengaluru
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
