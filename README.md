# LocalBiz Connect

**Local Business Promotion and Market Analytics Portal**  
*Cambridge Institute of Technology North Campus (CITNC), Bengaluru — Dept. of CSE (Artificial Intelligence and Machine Learning)*

**Team:** Monica B (`1AJ25CI046`), Gnana Jyothi P (`1AJ25CI029`), Nandini (`1AJ25CI050`)  
**Guide:** Dr. S J Sugumar, Dept. of ECE, CITNC

---

## Overview

**LocalBiz Connect** helps small neighbourhood businesses establish a digital storefront, promote local offers, track real customer engagement, and receive transparent, data-backed promotional recommendations — with **zero login required** for effortless evaluation and community access.

### Implemented Modules (A–H)

- **Module A — Home / Interactive Landing (`app/Home.py`)**: Interactive Three.js 3D neighbourhood plaza with automatic WebGL / `prefers-reduced-motion` SVG fallback, live SQLite pulse metrics, featured shops, and active offers.
- **Module B — Local Business Discovery (`app/pages/1_Discover.py`)**: Search by shop or product name and filter by category and neighbourhood.
- **Module C — Digital Shop Profiles (`app/pages/2_Shop_Profile.py`)**: Full shop profile, product catalogue, active offers, and live view/offer interaction tracking.
- **Module D & E — Demo Business Workspace (`app/pages/3_Demo_Workspace.py`)**: Zero-login owner workspace to add/edit/delete products, publish/manage promotional offers, inspect incoming enquiries, and register new shops.
- **Module F — Customer Interactions (`app/services/enquiries.py`, `app/services/events.py`)**: Real-time SQLite logging of `shop_view`, `product_view`, `offer_interaction`, and `enquiry_submitted` events plus validated customer enquiry submissions.
- **Module G — Analytics Dashboard (`app/pages/4_Dashboard.py`)**: Pandas aggregations and interactive Plotly charts with date-range and business filters, clearly distinguishing demo baseline activity from live session events.
- **Module H — Smart Promotional Recommendations (`app/pages/5_Recommendations.py`)**: Rule-based, explainable promotional suggestions with a *"Why am I seeing this?"* breakdown (no external API key required).

---

## Tech Stack

- **Frontend / App Framework:** Python + Streamlit
- **Database:** SQLite (`data/localbiz.db`, auto-initialized and idempotently seeded on first boot)
- **Analytics & Visualisation:** Pandas + Plotly
- **3D Hero:** Self-contained Three.js canvas (`app/assets/hero_scene/hero.html`) with SVG fallback
- **Testing:** Pytest

---

## Quick Start (Local)

```bash
# 1. Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
streamlit run app/Home.py
```

The SQLite database (`data/localbiz.db`) is automatically created and populated with idempotent demo data on first launch.

### Run Automated Tests

```bash
pytest -v
```

---

## Deployment Notes (Streamlit Community Cloud)

- **Entry point:** `app/Home.py`
- **Dependencies:** `requirements.txt`
- **Database behaviour:** On Streamlit Community Cloud's ephemeral container filesystem, `data/localbiz.db` initializes automatically from `app/db/schema.sql` and `app/db/seed_data.py` on boot, persisting across page switches and user sessions while the app container stays active.
- **Secrets:** No external API keys or secrets are required to run the application.

---

> **Public Prototype Notice:** This application is a public academic demo with preloaded sample businesses and zero login. A production rollout would add authentication, per-owner accounts, and access control.
