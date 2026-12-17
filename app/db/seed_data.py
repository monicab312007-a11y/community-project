"""Idempotent demo seed data loader for LocalBiz Connect."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta


SEED_BUSINESSES = [
    {
        "name": "Nandi Fresh Grocers",
        "category": "Grocery",
        "neighbourhood": "Yelahanka",
        "address": "14, 2nd Main Road, Yelahanka New Town, Bengaluru 560064",
        "contact_phone": "+91 98450 11223",
        "contact_email": "hello@nandifresh.local",
        "description": (
            "Neighbourhood farm-fresh vegetables, cold-pressed cooking oils, "
            "native millets, and daily pantry essentials sourced directly from North Bengaluru growers."
        ),
        "cover_image_url": "",
    },
    {
        "name": "Deccan Brew & Bakehouse",
        "category": "Food & Bakery",
        "neighbourhood": "Sahakara Nagar",
        "address": "88, 60 Feet Road, Sahakara Nagar, Bengaluru 560092",
        "contact_phone": "+91 99001 44556",
        "contact_email": "orders@deccanbrew.local",
        "description": (
            "Small-batch Chikmagalur filter coffee roasts, warm ragi sourdough loaves, "
            "and freshly baked snacks crafted every morning for students and families."
        ),
        "cover_image_url": "",
    },
    {
        "name": "Kaveri Handloom & Apparel",
        "category": "Apparel",
        "neighbourhood": "Malleswaram",
        "address": "21, 8th Cross, Sampige Road, Malleswaram, Bengaluru 560003",
        "contact_phone": "+91 97412 77889",
        "contact_email": "care@kaverihandloom.local",
        "description": (
            "Breathable cotton kurtas, handwoven Ilkal stoles, and everyday ethnic "
            "and campus wear supporting local weaving clusters."
        ),
        "cover_image_url": "",
    },
    {
        "name": "VoltEdge Tech & Repairs",
        "category": "Electronics",
        "neighbourhood": "Yelahanka",
        "address": "Shop 5, Doddaballapur Main Road, near CITNC Gate, Bengaluru 560064",
        "contact_phone": "+91 96111 33445",
        "contact_email": "support@voltedgetech.local",
        "description": (
            "Student-friendly laptop diagnostics, GaN fast chargers, mechanical keyboards, "
            "and same-day SSD and battery upgrades."
        ),
        "cover_image_url": "",
    },
    {
        "name": "Vidya Campus Bookstore",
        "category": "Books & Stationery",
        "neighbourhood": "Bagalur Cross",
        "address": "3, College Link Road, Bagalur Cross, Bengaluru 560063",
        "contact_phone": "+91 98867 99001",
        "contact_email": "desk@vidyabooks.local",
        "description": (
            "Engineering textbooks, AI & ML reference guides, lab record notebooks, "
            "technical drawing kits, and affordable spiral printing."
        ),
        "cover_image_url": "",
    },
    {
        "name": "Banyan Craft & Herbal Corner",
        "category": "Home & Wellness",
        "neighbourhood": "Hebbal",
        "address": "42, Kempapura Main Road, Hebbal, Bengaluru 560024",
        "contact_phone": "+91 95380 66112",
        "contact_email": "connect@banyancraft.local",
        "description": (
            "Handmade terracotta desk planters, cold-processed herbal soaps, "
            "and beeswax aroma candles made by neighbourhood artisans."
        ),
        "cover_image_url": "",
    },
]


def _seed_products_map() -> dict[str, list[dict]]:
    return {
        "Nandi Fresh Grocers": [
            {
                "name": "Cold-Pressed Groundnut Oil (1L)",
                "description": "Wood-pressed unrefined cooking oil rich in natural aroma.",
                "price": 320.0,
            },
            {
                "name": "Organic Foxtail Millet Pack (2kg)",
                "description": "Cleaned and ready-to-cook heritage millet from Karnataka farms.",
                "price": 210.0,
            },
            {
                "name": "Weekend Fresh Veg Basket",
                "description": "Curated 5 kg seasonal farm produce box delivered locally.",
                "price": 299.0,
            },
            {
                "name": "Wild Forest Honey (500g)",
                "description": "Raw unprocessed multiflora honey in reusable glass jar.",
                "price": 380.0,
            },
        ],
        "Deccan Brew & Bakehouse": [
            {
                "name": "Chikmagalur Filter Coffee Blend (250g)",
                "description": "80-20 Arabica-chicory dark roast ground fresh daily.",
                "price": 260.0,
            },
            {
                "name": "Ragi & Jaggery Millet Cookies (Box of 12)",
                "description": "Refined-sugar-free crunchy bakery cookies.",
                "price": 175.0,
            },
            {
                "name": "Country Garlic Sourdough Loaf",
                "description": "Slow-fermented 24-hour artisan bread loaf.",
                "price": 190.0,
            },
        ],
        "Kaveri Handloom & Apparel": [
            {
                "name": "Pure Cotton Indigo Kurta",
                "description": "Lightweight hand-block printed daily wear kurta.",
                "price": 890.0,
            },
            {
                "name": "Ilkal Handwoven Stole",
                "description": "Traditional bordered cotton-silk blend stole.",
                "price": 650.0,
            },
            {
                "name": "Linen Campus Overshirt",
                "description": "Breathable summer-weight shirt in earthy olive.",
                "price": 1150.0,
            },
        ],
        "VoltEdge Tech & Repairs": [
            {
                "name": "65W GaN Dual-Port Fast Charger",
                "description": "Compact USB-C PD charger for laptops and phones.",
                "price": 1499.0,
            },
            {
                "name": "Laptop Thermal Paste & Fan Service",
                "description": "Complete internal dust cleaning and thermal repasting.",
                "price": 599.0,
            },
            {
                "name": "Ergonomic Aluminium Laptop Stand",
                "description": "Foldable 6-angle riser with silicone grip pads.",
                "price": 849.0,
            },
            {
                "name": "NVMe 512GB Upgrade + OS Migration",
                "description": "High-speed SSD installation with data backup.",
                "price": 3299.0,
            },
        ],
        "Vidya Campus Bookstore": [
            {
                "name": "Hands-On Machine Learning Handbook",
                "description": "Latest edition reference text for CSE (AIML) courses.",
                "price": 780.0,
            },
            {
                "name": "Engineering Graph & Lab Record Bundle",
                "description": "Pack of 4 hardbound 200-page ruled/unruled lab records.",
                "price": 340.0,
            },
            {
                "name": "Dot-Grid Project Sketchbook (A4)",
                "description": "120 GSM bleed-proof paper for UI wireframes and notes.",
                "price": 220.0,
            },
        ],
        "Banyan Craft & Herbal Corner": [
            {
                "name": "Hand-Painted Terracotta Desk Planter",
                "description": "Breathable clay pot with drainage tray for indoor succulents.",
                "price": 280.0,
            },
            {
                "name": "Neem & Tulsi Cold-Process Soap Trio",
                "description": "Paraben-free handmade botanical bathing bars.",
                "price": 310.0,
            },
            {
                "name": "Lemongrass Soy Wax Jar Candle",
                "description": "Clean-burning 35-hour essential oil candle.",
                "price": 395.0,
            },
        ],
    }


def seed_demo_data(conn, force: bool = False) -> bool:
    """Populate initial demo businesses, products, offers, enquiries, and baseline events.

    Returns True if seed rows were inserted, False if seed data already existed.
    """
    existing = conn.execute(
        "SELECT COUNT(*) FROM businesses WHERE is_seed_data = 1"
    ).fetchone()[0]
    if existing > 0 and not force:
        return False

    if force:
        conn.execute("DELETE FROM analytics_events")
        conn.execute("DELETE FROM enquiries")
        conn.execute("DELETE FROM offers WHERE is_seed_data = 1")
        conn.execute("DELETE FROM products WHERE is_seed_data = 1")
        conn.execute("DELETE FROM businesses WHERE is_seed_data = 1")

    today = date.today()
    products_map = _seed_products_map()
    business_ids: dict[str, int] = {}
    product_ids: dict[str, list[int]] = {}

    for biz in SEED_BUSINESSES:
        cur = conn.execute(
            """
            INSERT INTO businesses (
                owner_id, name, category, neighbourhood, address,
                contact_phone, contact_email, description, cover_image_url,
                status, rejection_reason, is_seed_data
            ) VALUES (NULL, ?, ?, ?, ?, ?, ?, ?, ?, 'approved', '', 1)
            """,
            (
                biz["name"],
                biz["category"],
                biz["neighbourhood"],
                biz["address"],
                biz["contact_phone"],
                biz["contact_email"],
                biz["description"],
                biz["cover_image_url"],
            ),
        )
        biz_id = int(cur.lastrowid)
        business_ids[biz["name"]] = biz_id
        product_ids[biz["name"]] = []

        for prod in products_map.get(biz["name"], []):
            p_cur = conn.execute(
                """
                INSERT INTO products (
                    business_id, name, description, price, image_url, is_seed_data
                ) VALUES (?, ?, ?, ?, '', 1)
                """,
                (biz_id, prod["name"], prod["description"], prod["price"]),
            )
            product_ids[biz["name"]].append(int(p_cur.lastrowid))

    offers_spec = [
        {
            "biz": "Nandi Fresh Grocers",
            "prod_idx": 2,
            "title": "Weekend Farm Basket ₹50 Off",
            "description": "Flat ₹50 discount on every Weekend Fresh Veg Basket pickup.",
            "discount_type": "flat",
            "discount_value": 50.0,
            "valid_from": (today - timedelta(days=5)).isoformat(),
            "valid_to": (today + timedelta(days=14)).isoformat(),
        },
        {
            "biz": "Nandi Fresh Grocers",
            "prod_idx": 0,
            "title": "10% Off Cold-Pressed Oils",
            "description": "Introductory savings on wood-pressed groundnut oil.",
            "discount_type": "percent",
            "discount_value": 10.0,
            "valid_from": (today - timedelta(days=2)).isoformat(),
            "valid_to": (today + timedelta(days=3)).isoformat(),  # expiring soon
        },
        {
            "biz": "Deccan Brew & Bakehouse",
            "prod_idx": None,
            "title": "Student Morning Brew 15% Off",
            "description": "Show your college ID between 8 AM and 11 AM for 15% off store-wide.",
            "discount_type": "percent",
            "discount_value": 15.0,
            "valid_from": (today - timedelta(days=7)).isoformat(),
            "valid_to": (today + timedelta(days=20)).isoformat(),
        },
        {
            "biz": "Kaveri Handloom & Apparel",
            "prod_idx": 0,
            "title": "Festival Cotton Collection ₹120 Off",
            "description": "Flat ₹120 off on Pure Cotton Indigo Kurtas.",
            "discount_type": "flat",
            "discount_value": 120.0,
            "valid_from": (today - timedelta(days=3)).isoformat(),
            "valid_to": (today + timedelta(days=18)).isoformat(),
        },
        {
            "biz": "VoltEdge Tech & Repairs",
            "prod_idx": 1,
            "title": "Campus Exam Readiness Tune-Up 20% Off",
            "description": "20% off laptop thermal servicing and cooling fan cleanup.",
            "discount_type": "percent",
            "discount_value": 20.0,
            "valid_from": (today - timedelta(days=4)).isoformat(),
            "valid_to": (today + timedelta(days=12)).isoformat(),
        },
        {
            "biz": "VoltEdge Tech & Repairs",
            "prod_idx": 0,
            "title": "GaN Charger Flash Deal ₹200 Off",
            "description": "Limited-period flat ₹200 off the 65W GaN Dual-Port Charger.",
            "discount_type": "flat",
            "discount_value": 200.0,
            "valid_from": (today - timedelta(days=1)).isoformat(),
            "valid_to": (today + timedelta(days=4)).isoformat(),
        },
        {
            "biz": "Vidya Campus Bookstore",
            "prod_idx": 1,
            "title": "Semester Lab Record Bundle 12% Off",
            "description": "Save 12% when buying the 4-pack engineering lab record bundle.",
            "discount_type": "percent",
            "discount_value": 12.0,
            "valid_from": (today - timedelta(days=6)).isoformat(),
            "valid_to": (today + timedelta(days=25)).isoformat(),
        },
        {
            "biz": "Banyan Craft & Herbal Corner",
            "prod_idx": None,
            "title": "Eco Gift Combo 10% Off",
            "description": "10% off across planters, herbal soaps, and soy candles.",
            "discount_type": "percent",
            "discount_value": 10.0,
            "valid_from": (today - timedelta(days=2)).isoformat(),
            "valid_to": (today + timedelta(days=16)).isoformat(),
        },
    ]

    offer_ids: dict[str, list[int]] = {name: [] for name in business_ids}
    for offer in offers_spec:
        biz_id = business_ids[offer["biz"]]
        prod_id = (
            product_ids[offer["biz"]][offer["prod_idx"]]
            if offer["prod_idx"] is not None
            else None
        )
        o_cur = conn.execute(
            """
            INSERT INTO offers (
                business_id, product_id, title, description,
                discount_type, discount_value, valid_from, valid_to, is_seed_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                biz_id,
                prod_id,
                offer["title"],
                offer["description"],
                offer["discount_type"],
                offer["discount_value"],
                offer["valid_from"],
                offer["valid_to"],
            ),
        )
        offer_ids[offer["biz"]].append(int(o_cur.lastrowid))

    # Seed realistic baseline interactions across the last 10 days so Dashboard &
    # Recommendations work out-of-the-box while remaining real rows in analytics_events.
    now = datetime.now()
    seed_meta = json.dumps({"source": "demo_seed"})

    def add_event(
        event_type: str,
        biz_name: str,
        days_ago: int,
        prod_idx: int | None = None,
        offer_idx: int | None = None,
    ) -> None:
        biz_id = business_ids[biz_name]
        prod_id = product_ids[biz_name][prod_idx] if prod_idx is not None else None
        o_id = offer_ids[biz_name][offer_idx] if offer_idx is not None else None
        ts = (now - timedelta(days=days_ago, hours=(days_ago * 3) % 12)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        conn.execute(
            """
            INSERT INTO analytics_events (
                event_type, business_id, product_id, offer_id, metadata, occurred_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (event_type, biz_id, prod_id, o_id, seed_meta, ts),
        )

    # Shop views across all 6 shops
    shop_view_counts = {
        "Nandi Fresh Grocers": 14,
        "Deccan Brew & Bakehouse": 18,
        "Kaveri Handloom & Apparel": 9,
        "VoltEdge Tech & Repairs": 21,
        "Vidya Campus Bookstore": 12,
        "Banyan Craft & Herbal Corner": 7,
    }
    for biz_name, count in shop_view_counts.items():
        for i in range(count):
            add_event("shop_view", biz_name, days_ago=i % 10)

    # Product views — skewed intentionally so recommendations can spotlight stars & hidden gems
    product_view_spec = [
        ("Nandi Fresh Grocers", 0, 11),
        ("Nandi Fresh Grocers", 1, 3),
        ("Nandi Fresh Grocers", 2, 16),
        ("Nandi Fresh Grocers", 3, 2),
        ("Deccan Brew & Bakehouse", 0, 19),
        ("Deccan Brew & Bakehouse", 1, 14),
        ("Deccan Brew & Bakehouse", 2, 3),
        ("Kaveri Handloom & Apparel", 0, 10),
        ("Kaveri Handloom & Apparel", 1, 3),
        ("Kaveri Handloom & Apparel", 2, 2),
        ("VoltEdge Tech & Repairs", 0, 22),
        ("VoltEdge Tech & Repairs", 1, 15),
        ("VoltEdge Tech & Repairs", 2, 4),
        ("VoltEdge Tech & Repairs", 3, 3),
        ("Vidya Campus Bookstore", 0, 13),
        ("Vidya Campus Bookstore", 1, 11),
        ("Vidya Campus Bookstore", 2, 2),
        ("Banyan Craft & Herbal Corner", 0, 7),
        ("Banyan Craft & Herbal Corner", 1, 2),
        ("Banyan Craft & Herbal Corner", 2, 4),
    ]
    for biz_name, prod_idx, count in product_view_spec:
        for i in range(count):
            add_event("product_view", biz_name, days_ago=(i + prod_idx) % 10, prod_idx=prod_idx)

    # Offer interactions
    offer_click_spec = [
        ("Nandi Fresh Grocers", 0, 9),
        ("Nandi Fresh Grocers", 1, 4),
        ("Deccan Brew & Bakehouse", 0, 12),
        ("Kaveri Handloom & Apparel", 0, 5),
        ("VoltEdge Tech & Repairs", 0, 11),
        ("VoltEdge Tech & Repairs", 1, 8),
        ("Vidya Campus Bookstore", 0, 7),
        ("Banyan Craft & Herbal Corner", 0, 4),
    ]
    for biz_name, offer_idx, count in offer_click_spec:
        for i in range(count):
            add_event("offer_interaction", biz_name, days_ago=i % 8, offer_idx=offer_idx)

    # Sample enquiries (real customer enquiry records + matching analytics_events)
    enquiries_spec = [
        (
            "Nandi Fresh Grocers",
            2,
            "Ananya R",
            "ananya.r@example.com",
            "Do you deliver the Weekend Fresh Veg Basket to Yelahanka Phase 4 on Saturday morning?",
            3,
        ),
        (
            "Deccan Brew & Bakehouse",
            0,
            "Karthik M",
            "+91 98455 20192",
            "Can I pre-order 1kg of the Chikmagalur filter coffee grind for our hostel?",
            2,
        ),
        (
            "VoltEdge Tech & Repairs",
            1,
            "Rohan S",
            "rohan.citnc@example.com",
            "How long does the laptop thermal paste service take if I drop it off at 10 AM?",
            1,
        ),
        (
            "Vidya Campus Bookstore",
            0,
            "Priya K",
            "+91 97310 88412",
            "Is the latest edition of Hands-On Machine Learning in stock today?",
            1,
        ),
    ]
    for biz_name, prod_idx, cname, ccontact, msg, days_ago in enquiries_spec:
        biz_id = business_ids[biz_name]
        prod_id = product_ids[biz_name][prod_idx]
        ts = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            """
            INSERT INTO enquiries (
                business_id, product_id, customer_name, customer_contact, message, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (biz_id, prod_id, cname, ccontact, msg, ts),
        )
        conn.execute(
            """
            INSERT INTO analytics_events (
                event_type, business_id, product_id, offer_id, metadata, occurred_at
            ) VALUES ('enquiry_submitted', ?, ?, NULL, ?, ?)
            """,
            (biz_id, prod_id, seed_meta, ts),
        )

    conn.commit()
    return True
