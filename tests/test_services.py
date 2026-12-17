"""Unit and integration tests for LocalBiz Connect service modules."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[1] / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from db.connection import create_connection, init_schema
from db.seed_data import seed_demo_data
from services.analytics import get_analytics_summary, get_popular_products
from services.businesses import create_business, get_business, list_businesses
from services.enquiries import list_enquiries, submit_enquiry
from services.events import record_offer_interaction, record_view
from services.offers import create_offer, delete_offer, list_offers, update_offer
from services.products import create_product, delete_product, get_product, update_product
from services.recommendations import get_recommendations_report


@pytest.fixture()
def seeded_conn(tmp_path: Path):
    conn = create_connection(tmp_path / "test_services.db")
    init_schema(conn)
    seed_demo_data(conn)
    try:
        yield conn
    finally:
        conn.close()


def test_business_discovery_filters(seeded_conn) -> None:
    all_shops = list_businesses(conn=seeded_conn)
    assert len(all_shops) == 6

    yelahanka_shops = list_businesses(neighbourhood="Yelahanka", conn=seeded_conn)
    assert len(yelahanka_shops) == 2
    assert all(b["neighbourhood"] == "Yelahanka" for b in yelahanka_shops)

    bakery_shops = list_businesses(category="Food & Bakery", conn=seeded_conn)
    assert len(bakery_shops) == 1
    assert bakery_shops[0]["name"] == "Deccan Brew & Bakehouse"

    # Keyword search matches product name too
    charger_match = list_businesses(q="65W GaN", conn=seeded_conn)
    assert len(charger_match) == 1
    assert charger_match[0]["name"] == "VoltEdge Tech & Repairs"


def test_register_business_and_get_profile(seeded_conn) -> None:
    new_id = create_business(
        name="CITNC Student Print Hub",
        category="Services",
        neighbourhood="Bagalur Cross",
        contact_phone="+91 90000 12345",
        description="Thesis binding and colour printing.",
        conn=seeded_conn,
    )
    profile = get_business(new_id, conn=seeded_conn)
    assert profile is not None
    assert profile["business"]["name"] == "CITNC Student Print Hub"
    assert profile["business"]["is_seed_data"] == 0
    assert profile["products"] == []


def test_product_crud_and_validation(seeded_conn) -> None:
    biz = list_businesses(conn=seeded_conn)[0]
    pid = create_product(
        business_id=biz["business_id"],
        name="Organic Ragi Flour",
        price=145.0,
        description="Stone-ground finger millet flour.",
        conn=seeded_conn,
    )
    prod = get_product(pid, conn=seeded_conn)
    assert prod is not None
    assert prod["price"] == 145.0
    assert prod["is_seed_data"] == 0

    assert update_product(pid, conn=seeded_conn, name="Organic Ragi Flour (2kg)", price=280.0)
    updated = get_product(pid, conn=seeded_conn)
    assert updated["name"] == "Organic Ragi Flour (2kg)"
    assert updated["price"] == 280.0
    assert updated["updated_at"] is not None

    with pytest.raises(ValueError):
        create_product(biz["business_id"], "Invalid Free Item", 0.0, conn=seeded_conn)
    with pytest.raises(ValueError):
        create_product(biz["business_id"], "   ", 50.0, conn=seeded_conn)

    assert delete_product(pid, conn=seeded_conn) is True
    assert get_product(pid, conn=seeded_conn) is None


def test_offer_crud_and_validation(seeded_conn) -> None:
    biz = list_businesses(conn=seeded_conn)[0]
    today = date.today()
    oid = create_offer(
        business_id=biz["business_id"],
        title="Flash 15% Student Deal",
        discount_type="percent",
        discount_value=15.0,
        valid_from=today,
        valid_to=today + timedelta(days=5),
        conn=seeded_conn,
    )
    offers = list_offers(business_id=biz["business_id"], active_only=True, conn=seeded_conn)
    assert any(o["offer_id"] == oid and o["is_active"] for o in offers)

    assert update_offer(oid, conn=seeded_conn, discount_type="flat", discount_value=75.0)
    with pytest.raises(ValueError):
        create_offer(
            biz["business_id"],
            "Bad Date Offer",
            "percent",
            20.0,
            today,
            today - timedelta(days=1),
            conn=seeded_conn,
        )
    with pytest.raises(ValueError):
        create_offer(
            biz["business_id"],
            "Bad Percent Offer",
            "percent",
            150.0,
            today,
            today + timedelta(days=2),
            conn=seeded_conn,
        )

    assert delete_offer(oid, conn=seeded_conn) is True


def test_enquiry_and_event_tracking_with_analytics(seeded_conn) -> None:
    profile = get_business(list_businesses(conn=seeded_conn)[0]["business_id"], conn=seeded_conn)
    biz_id = profile["business"]["business_id"]
    prod_id = profile["products"][0]["product_id"]
    offer_id = profile["offers"][0]["offer_id"]

    before_events = seeded_conn.execute("SELECT COUNT(*) FROM analytics_events").fetchone()[0]
    before_enq = seeded_conn.execute("SELECT COUNT(*) FROM enquiries").fetchone()[0]

    record_view(biz_id, product_id=None, source="live", conn=seeded_conn)
    record_view(biz_id, product_id=prod_id, source="live", conn=seeded_conn)
    record_offer_interaction(offer_id, source="live", conn=seeded_conn)
    enq_id = submit_enquiry(
        business_id=biz_id,
        product_id=prod_id,
        customer_name="Meera K",
        customer_contact="meera@example.com",
        message="Is weekend delivery available near CITNC?",
        source="live",
        conn=seeded_conn,
    )

    assert enq_id > 0
    enquiries = list_enquiries(business_id=biz_id, conn=seeded_conn)
    assert any(e["enquiry_id"] == enq_id for e in enquiries)

    after_events = seeded_conn.execute("SELECT COUNT(*) FROM analytics_events").fetchone()[0]
    after_enq = seeded_conn.execute("SELECT COUNT(*) FROM enquiries").fetchone()[0]
    assert after_events == before_events + 4
    assert after_enq == before_enq + 1

    summary = get_analytics_summary(conn=seeded_conn)
    assert summary["total_events"] == after_events
    assert summary["live_events"] == 4
    assert summary["total_enquiries"] == after_enq

    popular = get_popular_products(limit=5, conn=seeded_conn)
    assert not popular.empty


def test_recommendations_threshold_and_rules(seeded_conn) -> None:
    # Seeded shop should have sufficient events and return explainable recommendations
    first_biz_id = list_businesses(conn=seeded_conn)[0]["business_id"]
    report = get_recommendations_report(first_biz_id, conn=seeded_conn)
    assert report["status"] == "ready"
    assert len(report["recommendations"]) >= 1
    first_rec = report["recommendations"][0]
    assert "rule_name" in first_rec and "explanation" in first_rec and "metrics" in first_rec

    # Brand new shop with 0 events must return insufficient_data
    new_biz_id = create_business("Empty Corner Store", "Grocery", "Hebbal", conn=seeded_conn)
    empty_report = get_recommendations_report(new_biz_id, conn=seeded_conn)
    assert empty_report["status"] == "insufficient_data"
    assert empty_report["recommendations"] == []
