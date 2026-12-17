"""Reusable HTML card renderers for shops, products, and promotional offers."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st


def render_shop_card(biz: dict[str, Any]) -> None:
    """Render a styled shop discovery card, clearly distinguishing real vs. sample shops."""
    name = html.escape(str(biz["name"]))
    category = html.escape(str(biz["category"]))
    neighbourhood = html.escape(str(biz["neighbourhood"]))
    desc = html.escape(str(biz.get("description") or "Local neighbourhood business."))
    if len(desc) > 125:
        desc = desc[:122] + "..."

    product_count = int(biz.get("product_count", 0))
    active_offers = int(biz.get("active_offer_count", 0))
    total_views = int(biz.get("total_views", 0))
    is_seed = bool(int(biz.get("is_seed_data", 0)))

    origin_badge = (
        '<span class="lb-badge lb-badge-neutral">Sample Demo</span>'
        if is_seed
        else '<span class="lb-badge lb-badge-green">Verified Local Shop</span>'
    )
    offer_badge = (
        f'<span class="lb-badge lb-badge-amber">{active_offers} Active Offer(s)</span>'
        if active_offers > 0
        else ""
    )

    st.markdown(
        f"""
        <div class="lb-card">
          <div style="margin-bottom:8px;">
            <span class="lb-badge lb-badge-green">{category}</span>
            <span class="lb-badge lb-badge-neutral">{neighbourhood}</span>
            {origin_badge}
          </div>
          <h4 style="margin:0 0 6px 0;font-size:1.08rem;">{name}</h4>
          <p style="font-size:0.88rem;color:#4B5563;margin:0 0 12px 0;line-height:1.45;">{desc}</p>
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;font-size:0.80rem;color:#6B7280;">
            <span>{product_count} products • {total_views} views</span>
            {offer_badge}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_discount_label(offer: dict[str, Any]) -> str:
    """Format discount value cleanly for display."""
    val = float(offer["discount_value"])
    if offer["discount_type"] == "percent":
        return f"{val:.0f}% OFF"
    return f"₹{val:.0f} OFF"


def render_offer_card(offer: dict[str, Any]) -> None:
    """Render an active or scheduled promotional offer card."""
    title = html.escape(str(offer["title"]))
    biz_name = html.escape(str(offer.get("business_name") or ""))
    hood = html.escape(str(offer.get("neighbourhood") or ""))
    prod_name = html.escape(str(offer.get("product_name") or "Store-wide"))
    desc = html.escape(str(offer.get("description") or ""))
    discount_lbl = html.escape(format_discount_label(offer))
    valid_to = html.escape(str(offer["valid_to"]))
    is_active = bool(offer.get("is_active", True))
    status_badge = (
        '<span class="lb-badge lb-badge-green">Active Now</span>'
        if is_active
        else '<span class="lb-badge lb-badge-neutral">Inactive / Scheduled</span>'
    )

    st.markdown(
        f"""
        <div class="lb-offer-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;">
            <span class="lb-badge lb-badge-amber">{discount_lbl}</span>
            {status_badge}
          </div>
          <h4 style="margin:0 0 4px 0;font-size:1.0rem;">{title}</h4>
          <div style="font-size:0.82rem;color:#2F6F4E;font-weight:600;margin-bottom:6px;">
            {biz_name}{f" • {hood}" if hood else ""} • Applies to: {prod_name}
          </div>
          <p style="font-size:0.85rem;color:#4B5563;margin:0 0 8px 0;">{desc}</p>
          <div style="font-size:0.78rem;color:#6B7280;">Valid until {valid_to}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
