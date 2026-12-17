# LocalBiz Connect

**Local Business Promotion and Market Analytics Portal**  
*Cambridge Institute of Technology North Campus (CITNC), Bengaluru — Dept. of CSE (Artificial Intelligence and Machine Learning)*

**Team:** Monica B (`1AJ25CI046`), Gnana Jyothi P (`1AJ25CI029`), Nandini (`1AJ25CI050`)  
**Guide:** Dr. S J Sugumar, Dept. of ECE, CITNC

---

## Overview

**LocalBiz Connect** is a community marketplace and analytics platform where **real local business owners** register their own accounts, get verified by an administrator, and manage their own digital storefronts — while **customers browse, discover, and submit enquiries without any login barrier**.

### Key Capabilities

- **Open Customer Discovery (`app/Home.py`, `app/pages/1_Discover.py`, `app/pages/2_Shop_Profile.py`)**:
  - Preserves the interactive Three.js 3D neighbourhood plaza with automatic WebGL / `prefers-reduced-motion` SVG fallback.
  - Customers search and filter **verified local businesses** by name, product, category, and location without creating an account.
  - Fictional sample shops are isolated inside a clearly labelled **Sample Demo Showcase** and never mixed into live community listings.
- **Business Owner Registration & Authentication (`app/pages/6_Register_Business.py`, `app/pages/3_Owner_Portal.py`)**:
  - Unique owner accounts with `bcrypt` password hashing and session management.
  - Isolated **Owner Dashboard** enforcing backend `owner_id` authorization across business profile editing, product management (including persistent image upload or URL), promotional offers, customer enquiries, owner-only analytics, and explainable recommendations.
- **Administrator Approval & Moderation (`app/pages/7_Admin.py`)**:
  - Secret-backed admin login (`ADMIN_USERNAME` and `ADMIN_PASSWORD` / `ADMIN_PASSWORD_HASH`) to review pending registrations, approve/reject listings, and suspend/reactivate businesses.
- **Analytics & Smart Recommendations (`app/pages/4_Dashboard.py`, `app/pages/5_Recommendations.py`)**:
  - Pandas + Plotly analytics strictly separating real recorded activity from sample demo activity.
  - Rule-based, explainable promotional recommendations computed from genuine recorded customer interactions.

---

## Tech Stack & Persistence

- **Frontend / App Framework:** Python + Streamlit
- **Authentication:** `bcrypt` password hashing + Streamlit session state
- **Database:** Dual-backend adapter (`app/db/connection.py`) supporting:
  - **PostgreSQL (e.g., Supabase)** via `DATABASE_URL` (`SQLAlchemy` + `pg8000`) for persistent cloud storage across Streamlit Community Cloud restarts.
  - **SQLite (`data/localbiz.db`)** as the local development default with automatic backward-compatible schema migration.
- **Analytics & Visualisation:** Pandas + Plotly
- **3D Hero:** Self-contained Three.js canvas (`app/assets/hero_scene/hero.html`) with SVG fallback
- **Testing:** Pytest

---

## Local Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
streamlit run app/Home.py
```

### Run Automated Tests

```bash
pytest -v
```

---

## Production Deployment (Streamlit Community Cloud + Supabase PostgreSQL)

- **Main file path:** `app/Home.py`
- **Dependencies:** `requirements.txt`
- **Recommended Streamlit Cloud Secrets** (*App Settings → Secrets*):
  ```toml
  DATABASE_URL = "postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres?sslmode=require"
  ADMIN_USERNAME = "your-admin-username"
  ADMIN_PASSWORD = "your-strong-admin-password"
  ```
  - Never commit secrets to GitHub.
  - Without `DATABASE_URL`, the app runs on local SQLite (`data/localbiz.db`), which is ephemeral on Streamlit Community Cloud restarts. Setting `DATABASE_URL` enables persistent PostgreSQL storage automatically.
