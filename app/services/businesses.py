"""Business discovery and shop profile service (Modules B & C)."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from db.connection import get_db


def _resolve_conn(conn: sqlite3.Connection | None) -> sqlite3.Connection:
    return conn if conn is not None else get_db()


def list_categories(conn: sqlite3.Connection | None = None) -> list[str]:
    """Return distinct business categories sorted alphabetically."""
    db = _resolve_conn(conn)
    rows = db.execute(
        "SELECT DISTINCT category FROM businesses ORDER BY category ASC"
    ).fetchall()
    return [str(r["category"]) for r in rows]


def list_neighbourhoods(conn: sqlite3.Connection | None = None) -> list[str]:
    """Return distinct neighbourhoods sorted alphabetically."""
    db = _resolve_conn(conn)
    rows = db.execute(
        "SELECT DISTINCT neighbourhood FROM businesses ORDER BY neighbourhood ASC"
    ).fetchall()
    return [str(r["neighbourhood"]) for r in rows]


def list_businesses(
    category: str | None = None,
    neighbourhood: str | None = None,
    q: str | None = None,
    conn: sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Search and filter participating businesses with product and active offer counts."""
    db = _resolve_conn(conn)
    today_str = date.today().isoformat()

    clauses: list[str] = []
    params: list[Any] = [today_str]

    if category and category != "All":
        clauses.append("b.category = ?")
        params.append(category.strip())
    if neighbourhood and neighbourhood != "All":
        clauses.append("b.neighbourhood = ?")
        params.append(neighbourhood.strip())
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        clauses.append(
            "(b.name LIKE ? OR b.description LIKE ? OR b.category LIKE ? OR b.neighbourhood LIKE ? "
            "OR EXISTS (SELECT 1 FROM products p2 WHERE p2.business_id = b.business_id AND p2.name LIKE ?))"
        )
        params.extend([pattern, pattern, pattern, pattern, pattern])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT
            b.*,
            (SELECT COUNT(*) FROM products p WHERE p.business_id = b.business_id) AS product_count,
            (
                SELECT COUNT(*) FROM offers o
                WHERE o.business_id = b.business_id
                  AND o.valid_from <= ?
                  AND o.valid_to >= ?
            ) AS active_offer_count,
            (
                SELECT COUNT(*) FROM analytics_events e
                WHERE e.business_id = b.business_id
                  AND e.event_type IN ('shop_view', 'product_view')
            ) AS total_views
        FROM businesses b
        {where_sql}
        ORDER BY b.is_seed_data DESC, total_views DESC, b.name ASC
    """
    # active_offer_count uses today_str twice
    full_params = [today_str, today_str] + params[1:]
    rows = db.execute(sql, full_params).fetchall()
    return [dict(r) for r in rows]


def get_business(
    business_id: int, conn: sqlite3.Connection | None = None
) -> dict[str, Any] | None:
    """Return a full business profile with its products and offers."""
    db = _resolve_conn(conn)
    biz_row = db.execute(
        "SELECT * FROM businesses WHERE business_id = ?",
        (int(business_id),),
    ).fetchone()
    if biz_row is None:
        return None

    today_str = date.today().isoformat()
    products = [
        dict(r)
        for r in db.execute(
            """
            SELECT * FROM products
            WHERE business_id = ?
            ORDER BY created_at DESC, product_id DESC
            """,
            (int(business_id),),
        ).fetchall()
    ]

    offers = []
    for row in db.execute(
        """
        SELECT o.*, p.name AS product_name
        FROM offers o
        LEFT JOIN products p ON p.product_id = o.product_id
        WHERE o.business_id = ?
        ORDER BY o.valid_to ASC, o.offer_id DESC
        """,
        (int(business_id),),
    ).fetchall():
        item = dict(row)
        item["is_active"] = bool(item["valid_from"] <= today_str <= item["valid_to"])
        offers.append(item)

    return {
        "business": dict(biz_row),
        "products": products,
        "offers": offers,
    }


def create_business(
    name: str,
    category: str,
    neighbourhood: str,
    address: str = "",
    contact_phone: str = "",
    contact_email: str = "",
    description: str = "",
    cover_image_url: str = "",
    conn: sqlite3.Connection | None = None,
) -> int:
    """Register a new digital shop profile (demo mode, non-seed)."""
    db = _resolve_conn(conn)
    clean_name = name.strip()
    clean_cat = category.strip()
    clean_hood = neighbourhood.strip()

    if not clean_name:
        raise ValueError("Business name is required.")
    if not clean_cat:
        raise ValueError("Category is required.")
    if not clean_hood:
        raise ValueError("Neighbourhood is required.")

    cur = db.execute(
        """
        INSERT INTO businesses (
            name, category, neighbourhood, address,
            contact_phone, contact_email, description, cover_image_url, is_seed_data
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
        """,
        (
            clean_name,
            clean_cat,
            clean_hood,
            address.strip(),
            contact_phone.strip(),
            contact_email.strip(),
            description.strip(),
            cover_image_url.strip(),
        ),
    )
    db.commit()
    return int(cur.lastrowid)
