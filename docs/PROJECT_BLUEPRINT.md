# PROJECT_BLUEPRINT: LocalBiz Connect

*Local Business Promotion and Market Analytics Portal — Implementation-Ready Technical Blueprint*

**Cambridge Institute of Technology North Campus (CITNC), Bengaluru — Dept. of CSE (Artificial Intelligence and Machine Learning)** · Community Project, Review 1 · Team: Monica B (1AJ25CI046), Gnana Jyothi P (1AJ25CI029), Nandini (1AJ25CI050) · Guide: Dr. S J Sugumar, Dept. of ECE, CITNC

---

## Key Specifications Implemented

See the complete approved blueprint provided for Review 1 covering:
- **Objectives (Slide 7):** Digital Storefront, Local Promotion, Customer Analytics, Smart Recommendations.
- **Modules A–H:** Home / 3D Neighbourhood Hero with SVG Fallback (`app/Home.py`), Local Business Discovery (`app/pages/1_Discover.py`), Digital Shop Profiles (`app/pages/2_Shop_Profile.py`), Demo Business Workspace (`app/pages/3_Demo_Workspace.py`), Business Analytics Dashboard (`app/pages/4_Dashboard.py`), and Smart Promotional Recommendations (`app/pages/5_Recommendations.py`).
- **Database Schema (`app/db/schema.sql`):** `businesses`, `products`, `offers`, `enquiries`, `analytics_events`.
- **Service Layer (`app/services/`):** Parameterized SQLite queries, Pandas aggregations, and explainable rule-based recommendations.
