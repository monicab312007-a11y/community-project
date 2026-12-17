"""Tests for database schema creation and idempotent seed data loading."""

from __future__ import annotations

import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from db.connection import create_connection, init_schema
from db.seed_data import SEED_BUSINESSES, seed_demo_data


def test_seed_data_loads_and_is_idempotent(tmp_path: Path) -> None:
    db_file = tmp_path / "test_seed.db"
    conn = create_connection(db_file)
    try:
        init_schema(conn)
        first_run = seed_demo_data(conn)
        assert first_run is True

        biz_count = conn.execute("SELECT COUNT(*) FROM businesses WHERE is_seed_data = 1").fetchone()[0]
        prod_count = conn.execute("SELECT COUNT(*) FROM products WHERE is_seed_data = 1").fetchone()[0]
        offer_count = conn.execute("SELECT COUNT(*) FROM offers WHERE is_seed_data = 1").fetchone()[0]
        event_count = conn.execute("SELECT COUNT(*) FROM analytics_events").fetchone()[0]
        enquiry_count = conn.execute("SELECT COUNT(*) FROM enquiries").fetchone()[0]

        assert biz_count == len(SEED_BUSINESSES)
        assert prod_count >= 18
        assert offer_count == 8
        assert event_count > 0
        assert enquiry_count == 4

        # Second run must not duplicate rows
        second_run = seed_demo_data(conn)
        assert second_run is False
        assert conn.execute("SELECT COUNT(*) FROM businesses").fetchone()[0] == biz_count
        assert conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == prod_count
        assert conn.execute("SELECT COUNT(*) FROM analytics_events").fetchone()[0] == event_count
    finally:
        conn.close()
