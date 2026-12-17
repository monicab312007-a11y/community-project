"""Offers and promotions management service with backend ownership enforcement."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from db.connection import DBConnection, get_db
from services.businesses import require_business_owner


def _resolve_conn(conn: DBConnection | sqlite3.Connection | None) -> Any:
    return conn if conn is not None else get_db()


def _to_iso_date(val: str | date) -> str:
    if isinstance(val, date):
        return val.isoformat()
    return date.fromisoformat(str(val).strip()[:10]).isoformat()


def _validate_offer_fields(
    title: str,
    discount_type: str,
    discount_value: float,
    valid_from: str | date,
    valid_to: str | date,
) -> tuple[str, str, float, str, str]:
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Offer title is required.")
    if discount_type not in ("percent", "flat"):
        raise ValueError("Discount type must be 'percent' or 'flat'.")
    val = float(discount_value)
    if val <= 0:
        raise ValueError("Discount value must be greater than 0.")
    if discount_type == "percent" and val > 100:
        raise ValueError("Percentage discount cannot exceed 100%.")
    start_iso = _to_iso_date(valid_from)
    end_iso = _to_iso_date(valid_to)
    if end_iso < start_iso:
        raise ValueError("Offer end date must be on or after the start date.")
    return clean_title, discount_type, val, start_iso, end_iso


def list_offers(
    business_id: int | None = None,
    active_only: bool = False,
    owner_id: int | None = None,
    include_seed: bool = False,
    seed_only: bool = False,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """List offers with computed active status and optional scope/ownership filtering."""
    db = _resolve_conn(conn)
    if owner_id is not None and business_id is not None:
        require_business_owner(business_id, owner_id, conn=db)

    today_iso = date.today().isoformat()
    clauses: list[str] = []
    params: list[Any] = []

    if business_id is not None:
        clauses.append("o.business_id = ?")
        params.append(int(business_id))
    elif owner_id is not None:
        clauses.append("b.owner_id = ? AND b.is_seed_data = 0")
        params.append(int(owner_id))
    elif seed_only:
        clauses.append("b.is_seed_data = 1")
    elif not include_seed:
        clauses.append("b.is_seed_data = 0 AND b.status = 'approved'")

    if active_only:
        clauses.append("o.valid_from <= ? AND o.valid_to >= ?")
        params.extend([today_iso, today_iso])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = db.execute(
        f"""
        SELECT o.*, b.name AS business_name, b.neighbourhood, p.name AS product_name
        FROM offers o
        JOIN businesses b ON b.business_id = o.business_id
        LEFT JOIN products p ON p.product_id = o.product_id
        {where_sql}
        ORDER BY o.valid_to ASC, o.offer_id DESC
        """,
        params,
    ).fetchall()

    result = []
    for r in rows:
        item = dict(r)
        vf = str(item["valid_from"])[:10]
        vt = str(item["valid_to"])[:10]
        item["valid_from"] = vf
        item["valid_to"] = vt
        item["is_active"] = bool(vf <= today_iso <= vt)
        result.append(item)
    return result


def list_featured_offers(
    limit: int = 6,
    seed_only: bool = False,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Return active offers for real community businesses (or sample showcase when seed_only=True)."""
    return list_offers(active_only=True, seed_only=seed_only, conn=conn)[:limit]


def create_offer(
    business_id: int,
    title: str,
    discount_type: str,
    discount_value: float,
    valid_from: str | date,
    valid_to: str | date,
    product_id: int | None = None,
    description: str = "",
    owner_id: int | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> int:
    """Create a validated promotional offer, verifying business ownership if owner_id is set."""
    db = _resolve_conn(conn)
    if owner_id is not None:
        require_business_owner(business_id, owner_id, conn=db)

    if product_id is not None:
        prod_row = db.execute(
            "SELECT business_id FROM products WHERE product_id = ?",
            (int(product_id),),
        ).fetchone()
        if prod_row is None or int(prod_row["business_id"]) != int(business_id):
            raise ValueError("Selected product does not belong to this business.")

    clean_title, d_type, d_val, start_iso, end_iso = _validate_offer_fields(
        title, discount_type, discount_value, valid_from, valid_to
    )
    cur = db.execute(
        """
        INSERT INTO offers (
            business_id, product_id, title, description,
            discount_type, discount_value, valid_from, valid_to, is_seed_data
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
        """,
        (
            int(business_id),
            int(product_id) if product_id is not None else None,
            clean_title,
            description.strip(),
            d_type,
            d_val,
            start_iso,
            end_iso,
        ),
    )
    db.commit()
    return int(cur.lastrowid)


def update_offer(
    offer_id: int,
    owner_id: int | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
    **fields: Any,
) -> bool:
    """Update an existing offer after verifying ownership."""
    db = _resolve_conn(conn)
    existing = db.execute(
        "SELECT * FROM offers WHERE offer_id = ?", (int(offer_id),)
    ).fetchone()
    if existing is None:
        return False

    ex = dict(existing)
    if owner_id is not None:
        require_business_owner(int(ex["business_id"]), owner_id, conn=db)

    clean_title, d_type, d_val, start_iso, end_iso = _validate_offer_fields(
        str(fields.get("title", ex["title"])),
        str(fields.get("discount_type", ex["discount_type"])),
        float(fields.get("discount_value", ex["discount_value"])),
        fields.get("valid_from", ex["valid_from"]),
        fields.get("valid_to", ex["valid_to"]),
    )
    product_id = fields.get("product_id", ex["product_id"])
    description = str(fields.get("description", ex["description"] or "")).strip()

    db.execute(
        """
        UPDATE offers
        SET product_id = ?, title = ?, description = ?,
            discount_type = ?, discount_value = ?, valid_from = ?, valid_to = ?
        WHERE offer_id = ?
        """,
        (
            int(product_id) if product_id is not None else None,
            clean_title,
            description,
            d_type,
            d_val,
            start_iso,
            end_iso,
            int(offer_id),
        ),
    )
    db.commit()
    return True


def delete_offer(
    offer_id: int,
    owner_id: int | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> bool:
    """Delete an offer by ID after verifying ownership."""
    db = _resolve_conn(conn)
    existing = db.execute(
        "SELECT business_id FROM offers WHERE offer_id = ?", (int(offer_id),)
    ).fetchone()
    if existing is None:
        return False

    if owner_id is not None:
        require_business_owner(int(existing["business_id"]), owner_id, conn=db)

    cur = db.execute("DELETE FROM offers WHERE offer_id = ?", (int(offer_id),))
    db.commit()
    return cur.rowcount > 0
