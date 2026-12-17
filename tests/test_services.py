"""Comprehensive tests for auth, owner isolation, admin approval, persistence, and analytics."""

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
from services.admin import (
    get_admin_summary,
    list_businesses_for_admin,
    set_business_status,
    verify_admin_credentials,
)
from services.analytics import get_analytics_summary, get_popular_products
from services.auth import authenticate_owner, register_owner
from services.businesses import (
    get_business,
    list_businesses,
    update_business_profile,
)
from services.enquiries import list_enquiries, submit_enquiry
from services.events import record_offer_interaction, record_view
from services.offers import create_offer, delete_offer, list_offers, update_offer
from services.products import (
    create_product,
    delete_product,
    encode_uploaded_image,
    get_product,
    update_product,
)
from services.recommendations import get_recommendations_report


@pytest.fixture()
def seeded_conn(tmp_path: Path):
    conn = create_connection(tmp_path / "test_community.db")
    init_schema(conn)
    seed_demo_data(conn)
    try:
        yield conn
    finally:
        conn.close()


def _register_sample_owner(conn, email: str = "owner1@shop.local", biz_name: str = "Asha Millets"):
    return register_owner(
        owner_name="Asha Rao",
        email=email,
        phone="+91 98450 55501",
        password="StrongPassword123",
        business_name=biz_name,
        category="Grocery",
        neighbourhood="Yelahanka",
        address="12 Main Rd, Yelahanka",
        description="Fresh organic millets and cold-pressed oils.",
        conn=conn,
    )


def test_1_2_3_4_owner_registration_login_and_incorrect_password(seeded_conn) -> None:
    reg = _register_sample_owner(seeded_conn)
    assert reg["status"] == "pending"

    # Duplicate email must fail
    with pytest.raises(ValueError):
        _register_sample_owner(seeded_conn)

    # Incorrect password returns None
    assert authenticate_owner("owner1@shop.local", "WrongPass999", conn=seeded_conn) is None

    # Correct login succeeds and does not expose password_hash
    user = authenticate_owner("OWNER1@shop.local", "StrongPassword123", conn=seeded_conn)
    assert user is not None
    assert user["email"] == "owner1@shop.local"
    assert user["business_id"] == reg["business_id"]
    assert "password_hash" not in user


def test_5_6_12_admin_approval_and_real_vs_sample_separation(seeded_conn) -> None:
    # Initially 0 real approved businesses in live marketplace (6 sample shops stay separate)
    assert list_businesses(include_seed=False, conn=seeded_conn) == []
    assert len(list_businesses(seed_only=True, conn=seeded_conn)) == 6

    reg = _register_sample_owner(seeded_conn)
    biz_id = reg["business_id"]

    # Pending business must NOT appear in public marketplace or public Shop Profile
    assert list_businesses(include_seed=False, conn=seeded_conn) == []
    assert get_business(biz_id, conn=seeded_conn) is None

    # Admin lists pending business and approves it
    pending = list_businesses_for_admin(status_filter="pending", conn=seeded_conn)
    assert len(pending) == 1 and pending[0]["business_id"] == biz_id
    assert set_business_status(biz_id, "approved", conn=seeded_conn) is True

    # Approved business now appears in live marketplace without login
    live_shops = list_businesses(include_seed=False, conn=seeded_conn)
    assert len(live_shops) == 1
    assert live_shops[0]["name"] == "Asha Millets"
    assert get_business(biz_id, conn=seeded_conn) is not None

    # Suspending removes it from public marketplace immediately
    set_business_status(biz_id, "suspended", reason="Test suspension", conn=seeded_conn)
    assert list_businesses(include_seed=False, conn=seeded_conn) == []
    assert get_business(biz_id, conn=seeded_conn) is None


def test_admin_secret_verification_no_hardcoded_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ADMIN_USERNAME", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("LOCALBIZ_ADMIN_USERNAME", raising=False)
    monkeypatch.delenv("LOCALBIZ_ADMIN_PASSWORD", raising=False)
    assert verify_admin_credentials("admin", "admin123") is False

    monkeypatch.setenv("ADMIN_USERNAME", "citnc_admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "SuperSecret!2026")
    assert verify_admin_credentials("citnc_admin", "SuperSecret!2026") is True
    assert verify_admin_credentials("citnc_admin", "wrong") is False


def test_7_8_9_10_owner_products_offers_enquiries_and_analytics(seeded_conn) -> None:
    reg = _register_sample_owner(seeded_conn)
    owner_id = reg["user_id"]
    biz_id = reg["business_id"]
    set_business_status(biz_id, "approved", conn=seeded_conn)

    # Product creation with uploaded image data URI + edit + delete
    img_uri = encode_uploaded_image(b"\x89PNG\r\n\x1a\nfakebytes", "image/png")
    pid = create_product(
        business_id=biz_id,
        name="Organic Ragi Flour",
        price=145.0,
        description="Stone-ground millet flour.",
        image_url=img_uri,
        owner_id=owner_id,
        conn=seeded_conn,
    )
    prod = get_product(pid, conn=seeded_conn)
    assert prod is not None and prod["image_url"].startswith("data:image/png;base64,")
    assert update_product(pid, owner_id=owner_id, conn=seeded_conn, price=160.0) is True

    # Offer create + update
    today = date.today()
    oid = create_offer(
        business_id=biz_id,
        title="Launch 15% Off",
        discount_type="percent",
        discount_value=15.0,
        valid_from=today,
        valid_to=today + timedelta(days=7),
        product_id=pid,
        owner_id=owner_id,
        conn=seeded_conn,
    )
    assert update_offer(oid, owner_id=owner_id, conn=seeded_conn, discount_value=20.0) is True

    # Real customer interactions (no login)
    record_view(biz_id, product_id=None, source="live", conn=seeded_conn)
    record_view(biz_id, product_id=pid, source="live", conn=seeded_conn)
    record_offer_interaction(oid, source="live", conn=seeded_conn)
    enq_id = submit_enquiry(
        business_id=biz_id,
        product_id=pid,
        customer_name="Meera K",
        customer_contact="meera@example.com",
        message="Do you deliver 5kg packs?",
        conn=seeded_conn,
    )
    assert enq_id > 0

    # Owner analytics strictly reflects ONLY this business's 4 real events (zero sample events)
    summary = get_analytics_summary(business_id=biz_id, owner_id=owner_id, scope="real", conn=seeded_conn)
    assert summary["total_events"] == 4
    assert summary["total_views"] == 2
    assert summary["offer_interactions"] == 1
    assert summary["total_enquiries"] == 1

    # Recommendations computed from genuine recorded activity (>= 3 events)
    rec_report = get_recommendations_report(biz_id, owner_id=owner_id, conn=seeded_conn)
    assert rec_report["status"] == "ready"
    assert len(rec_report["recommendations"]) >= 1

    # Popular products & delete cleanup
    pop = get_popular_products(business_id=biz_id, owner_id=owner_id, scope="real", conn=seeded_conn)
    assert len(pop) == 1
    assert delete_offer(oid, owner_id=owner_id, conn=seeded_conn) is True
    assert delete_product(pid, owner_id=owner_id, conn=seeded_conn) is True


def test_11_two_owners_cannot_access_or_modify_each_others_data(seeded_conn) -> None:
    o1 = _register_sample_owner(seeded_conn, email="owner_a@shop.local", biz_name="Owner A Shop")
    o2 = _register_sample_owner(seeded_conn, email="owner_b@shop.local", biz_name="Owner B Shop")

    set_business_status(o1["business_id"], "approved", conn=seeded_conn)
    set_business_status(o2["business_id"], "approved", conn=seeded_conn)

    p1 = create_product(o1["business_id"], "Owner A Item", 100.0, owner_id=o1["user_id"], conn=seeded_conn)
    off1 = create_offer(
        o1["business_id"],
        "Owner A Offer",
        "flat",
        25.0,
        date.today(),
        date.today() + timedelta(days=5),
        owner_id=o1["user_id"],
        conn=seeded_conn,
    )

    # Owner B must be blocked by backend service layer on every operation targeting Owner A
    with pytest.raises(PermissionError):
        update_business_profile(
            o1["business_id"], o2["user_id"], "Hijacked", "Grocery", "Hebbal", conn=seeded_conn
        )
    with pytest.raises(PermissionError):
        create_product(o1["business_id"], "Injected", 50.0, owner_id=o2["user_id"], conn=seeded_conn)
    with pytest.raises(PermissionError):
        update_product(p1, owner_id=o2["user_id"], conn=seeded_conn, price=1.0)
    with pytest.raises(PermissionError):
        delete_product(p1, owner_id=o2["user_id"], conn=seeded_conn)
    with pytest.raises(PermissionError):
        create_offer(
            o1["business_id"], "Hijack Offer", "flat", 10.0, date.today(), date.today(),
            owner_id=o2["user_id"], conn=seeded_conn,
        )
    with pytest.raises(PermissionError):
        update_offer(off1, owner_id=o2["user_id"], conn=seeded_conn, discount_value=99.0)
    with pytest.raises(PermissionError):
        delete_offer(off1, owner_id=o2["user_id"], conn=seeded_conn)
    with pytest.raises(PermissionError):
        list_enquiries(business_id=o1["business_id"], owner_id=o2["user_id"], conn=seeded_conn)
    with pytest.raises(PermissionError):
        get_analytics_summary(business_id=o1["business_id"], owner_id=o2["user_id"], conn=seeded_conn)
    with pytest.raises(PermissionError):
        get_recommendations_report(o1["business_id"], owner_id=o2["user_id"], conn=seeded_conn)


def test_13_database_persistence_across_reconnect(tmp_path: Path) -> None:
    db_file = tmp_path / "persistent.db"
    conn1 = create_connection(db_file)
    init_schema(conn1)
    seed_demo_data(conn1)
    reg = _register_sample_owner(conn1, email="persist@shop.local", biz_name="Persist Bakery")
    set_business_status(reg["business_id"], "approved", conn=conn1)
    create_product(reg["business_id"], "Ragi Loaf", 95.0, owner_id=reg["user_id"], conn=conn1)
    conn1.close()

    # Reopen connection simulating app restart
    conn2 = create_connection(db_file)
    try:
        init_schema(conn2)
        seed_demo_data(conn2)
        user = authenticate_owner("persist@shop.local", "StrongPassword123", conn=conn2)
        assert user is not None
        live = list_businesses(include_seed=False, conn=conn2)
        assert len(live) == 1 and live[0]["name"] == "Persist Bakery"
        assert live[0]["product_count"] == 1
        adm = get_admin_summary(conn=conn2)
        assert adm["approved"] == 1 and adm["total_owners"] == 1
    finally:
        conn2.close()
