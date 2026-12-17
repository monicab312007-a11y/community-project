"""Business discovery, shop profile, and ownership enforcement service."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from db.connection import DBConnection, get_db


def _resolve_conn(conn: DBConnection | sqlite3.Connection | None) -> Any:
    return conn if conn is not None else get_db()


def require_business_owner(
    business_id: int,
    owner_id: int,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> dict[str, Any]:
    """Verify in the backend/DB that the given owner_id owns business_id."""
    db = _resolve_conn(conn)
    row = db.execute(
        "SELECT * FROM businesses WHERE business_id = ?",
        (int(business_id),),
    ).fetchone()
    if row is None:
        raise ValueError(f"Business {business_id} does not exist.")
    biz = dict(row)
    if int(biz.get("is_seed_data", 0)) == 1 or biz.get("owner_id") is None:
        raise PermissionError("Sample demo shops cannot be modified by business owners.")
    if int(biz["owner_id"]) != int(owner_id):
        raise PermissionError("Access denied: you do not have permission to access this business.")
    return biz


def _scope_clause(include_seed: bool, seed_only: bool) -> str:
    if seed_only:
        return "b.is_seed_data = 1"
    if include_seed:
        return "(b.is_seed_data = 1 OR (b.is_seed_data = 0 AND b.status = 'approved'))"
    return "b.is_seed_data = 0 AND b.status = 'approved'"


def list_categories(
    include_seed: bool = False,
    seed_only: bool = False,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[str]:
    """Return distinct business categories within the requested marketplace scope."""
    db = _resolve_conn(conn)
    scope_sql = _scope_clause(include_seed=include_seed, seed_only=seed_only)
    rows = db.execute(
        f"SELECT DISTINCT b.category FROM businesses b WHERE {scope_sql} ORDER BY b.category ASC"
    ).fetchall()
    return [str(r["category"]) for r in rows]


def list_neighbourhoods(
    include_seed: bool = False,
    seed_only: bool = False,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[str]:
    """Return distinct neighbourhoods within the requested marketplace scope."""
    db = _resolve_conn(conn)
    scope_sql = _scope_clause(include_seed=include_seed, seed_only=seed_only)
    rows = db.execute(
        f"SELECT DISTINCT b.neighbourhood FROM businesses b WHERE {scope_sql} ORDER BY b.neighbourhood ASC"
    ).fetchall()
    return [str(r["neighbourhood"]) for r in rows]


def list_businesses(
    category: str | None = None,
    neighbourhood: str | None = None,
    q: str | None = None,
    include_seed: bool = False,
    seed_only: bool = False,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Search and filter businesses. Defaults strictly to approved real community shops."""
    db = _resolve_conn(conn)
    today_str = date.today().isoformat()

    clauses: list[str] = [_scope_clause(include_seed=include_seed, seed_only=seed_only)]
    params: list[Any] = []

    if category and category != "All":
        clauses.append("b.category = ?")
        params.append(category.strip())
    if neighbourhood and neighbourhood != "All":
        clauses.append("b.neighbourhood = ?")
        params.append(neighbourhood.strip())
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        clauses.append(
            "(LOWER(b.name) LIKE LOWER(?) OR LOWER(b.description) LIKE LOWER(?) "
            "OR LOWER(b.category) LIKE LOWER(?) OR LOWER(b.neighbourhood) LIKE LOWER(?) "
            "OR EXISTS (SELECT 1 FROM products p2 WHERE p2.business_id = b.business_id "
            "AND LOWER(p2.name) LIKE LOWER(?)))"
        )
        params.extend([pattern, pattern, pattern, pattern, pattern])

    where_sql = f"WHERE {' AND '.join(clauses)}"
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
        ORDER BY total_views DESC, b.created_at DESC, b.name ASC
    """
    full_params = [today_str, today_str] + params
    rows = db.execute(sql, full_params).fetchall()
    return [dict(r) for r in rows]


def list_owner_businesses(
    owner_id: int,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Return businesses owned exclusively by the authenticated owner_id."""
    db = _resolve_conn(conn)
    rows = db.execute(
        """
        SELECT * FROM businesses
        WHERE owner_id = ? AND is_seed_data = 0
        ORDER BY business_id ASC
        """,
        (int(owner_id),),
    ).fetchall()
    return [dict(r) for r in rows]


def get_business(
    business_id: int,
    viewer_owner_id: int | None = None,
    allow_unapproved: bool = False,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Return a business profile with products & offers if publicly visible or owned by viewer."""
    db = _resolve_conn(conn)
    biz_row = db.execute(
        "SELECT * FROM businesses WHERE business_id = ?",
        (int(business_id),),
    ).fetchone()
    if biz_row is None:
        return None

    biz = dict(biz_row)
    is_public = int(biz.get("is_seed_data", 0)) == 1 or biz.get("status") == "approved"
    is_owner = (
        viewer_owner_id is not None
        and biz.get("owner_id") is not None
        and int(biz["owner_id"]) == int(viewer_owner_id)
    )
    if not (is_public or is_owner or allow_unapproved):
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
        vf = str(item["valid_from"])[:10]
        vt = str(item["valid_to"])[:10]
        item["valid_from"] = vf
        item["valid_to"] = vt
        item["is_active"] = bool(vf <= today_str <= vt)
        offers.append(item)

    return {
        "business": biz,
        "products": products,
        "offers": offers,
    }


def update_business_profile(
    business_id: int,
    owner_id: int,
    name: str,
    category: str,
    neighbourhood: str,
    address: str = "",
    contact_phone: str = "",
    contact_email: str = "",
    description: str = "",
    cover_image_url: str = "",
    conn: DBConnection | sqlite3.Connection | None = None,
) -> bool:
    """Update a business profile after enforcing backend ownership verification."""
    db = _resolve_conn(conn)
    require_business_owner(business_id, owner_id, conn=db)

    clean_name = name.strip()
    clean_cat = category.strip()
    clean_hood = neighbourhood.strip()
    if len(clean_name) < 2:
        raise ValueError("Business name must be at least 2 characters.")
    if not clean_cat:
        raise ValueError("Category is required.")
    if not clean_hood:
        raise ValueError("Neighbourhood / location is required.")

    db.execute(
        """
        UPDATE businesses
        SET name = ?, category = ?, neighbourhood = ?, address = ?,
            contact_phone = ?, contact_email = ?, description = ?, cover_image_url = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE business_id = ? AND owner_id = ? AND is_seed_data = 0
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
            int(business_id),
            int(owner_id),
        ),
    )
    db.commit()
    return True


def create_business(
    name: str,
    category: str,
    neighbourhood: str,
    address: str = "",
    contact_phone: str = "",
    contact_email: str = "",
    description: str = "",
    cover_image_url: str = "",
    owner_id: int | None = None,
    status: str = "approved",
    conn: DBConnection | sqlite3.Connection | None = None,
) -> int:
    """Create a business profile (used internally and in tests)."""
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
    if status not in ("pending", "approved", "rejected", "suspended"):
        raise ValueError("Invalid business status.")

    cur = db.execute(
        """
        INSERT INTO businesses (
            owner_id, name, category, neighbourhood, address,
            contact_phone, contact_email, description, cover_image_url,
            status, rejection_reason, is_seed_data
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', 0)
        """,
        (
            int(owner_id) if owner_id is not None else None,
            clean_name,
            clean_cat,
            clean_hood,
            address.strip(),
            contact_phone.strip(),
            contact_email.strip(),
            description.strip(),
            cover_image_url.strip(),
            status,
        ),
    )
    db.commit()
    return int(cur.lastrowid)
