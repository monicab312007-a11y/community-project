"""Isolated 3D neighbourhood hero component with reduced-motion/WebGL fallback."""

from __future__ import annotations

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

HERO_DIR = Path(__file__).resolve().parents[1] / "assets" / "hero_scene"
HERO_HTML_PATH = HERO_DIR / "hero.html"
FALLBACK_SVG_PATH = HERO_DIR / "fallback.svg"


def render_hero_3d(force_static: bool = False) -> None:
    """Render the interactive Three.js neighbourhood plaza or its static SVG fallback."""
    html_template = HERO_HTML_PATH.read_text(encoding="utf-8")
    fallback_svg = FALLBACK_SVG_PATH.read_text(encoding="utf-8")

    rendered_html = html_template.replace("__FALLBACK_SVG__", fallback_svg).replace(
        "__FORCE_STATIC__", "true" if force_static else "false"
    )
    components.html(rendered_html, height=372, scrolling=False)
