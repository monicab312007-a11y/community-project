"""Shared navigation, CSS theme injection, and prototype disclosure footer."""

from __future__ import annotations

import base64
import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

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


def render_topbar(active_page: str = "Home") -> None:
    """Render the shared LocalBiz Connect header and page-link navigation."""
    inject_theme()
    logo_uri = _logo_data_uri()
    logo_html = (
        f'<img src="{logo_uri}" alt="LocalBiz Connect logo" width="38" height="38" '
        'style="border-radius:10px;display:block;" />'
        if logo_uri
        else ""
    )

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
          <div class="lb-prototype-pill">Zero-Login Public Demo • CITNC Community Project</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    nav_cols = st.columns([0.85, 0.95, 1.15, 1.35, 1.0, 1.15])
    pages = [
        ("Home.py", "Home", "🏠"),
        ("pages/1_Discover.py", "Discover", "🔎"),
        ("pages/2_Shop_Profile.py", "Shop Profile", "🏪"),
        ("pages/3_Demo_Workspace.py", "Workspace", "🛠️"),
        ("pages/4_Dashboard.py", "Analytics", "📊"),
        ("pages/5_Recommendations.py", "Smart Picks", "💡"),
    ]
    for col, (target, label, icon) in zip(nav_cols, pages):
        with col:
            st.page_link(
                target,
                label=label,
                icon=icon,
                use_container_width=True,
                disabled=(label == active_page),
            )


def render_footer() -> None:
    """Render the mandatory public-prototype disclosure footer (Section 7)."""
    st.markdown(
        """
        <div class="lb-footer">
          <div>
            <strong>Public prototype — demo data, no account system.</strong>
            A production rollout would add authentication, per-owner accounts and access control.
          </div>
          <div>
            Team: Monica B, Gnana Jyothi P, Nandini • Guide: Dr. S J Sugumar • CITNC Bengaluru
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
