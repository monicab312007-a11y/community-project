"""Customer enquiry service with ownership enforcement for reading owner enquiries."""

from __future__ import annotations

import sqlite3
from typing import Any

from db.connection import DBConnection, get_db
from services.businesses import require_business_owner
from services.events import record_enquiry_event


def _resolve_conn(conn: DBConnection | sqlite3.Connection | None) -> Any:
    return conn if conn is not None else get_db()


def submit_enquiry(
    business_id: int,
    product_id: int | None,
    customer_name: str,
    customer_contact: str,
    message: str,
    source: str | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> int:
    """Validate and save a customer enquiry, and log an enquiry_submitted event."""
    db = _resolve_conn(conn)
    clean_name = customer_name.strip()
    clean_contact = customer_contact.strip()
    clean_message = message.strip()

    if len(clean_name) < 2:
        raise ValueError("Please enter your name (at least 2 characters).")
    if len(clean_contact) < 5:
        raise ValueError("Please enter a valid phone number or email address.")
    if len(clean_message) < 5:
        raise ValueError("Please write a brief enquiry message (at least 5 characters).")

    biz = db.execute(
        "SELECT business_id, is_seed_data, status FROM businesses WHERE business_id = ?",
        (int(business_id),),
    ).fetchone()
    if biz is None:
        raise ValueError("Selected business does not exist.")
    if int(biz["is_seed_data"]) == 0 and biz["status"] != "approved":
        raise ValueError("Enquiries can only be sent to approved active businesses.")

    effective_source = source or ("sample_preview" if int(biz["is_seed_data"]) == 1 else "live")

    cur = db.execute(
        """
        INSERT INTO enquiries (
            business_id, product_id, customer_name, customer_contact, message
        ) VALUES (?, ?, ?, ?, ?)
        """,
        (
            int(business_id),
            int(product_id) if product_id is not None else None,
            clean_name,
            clean_contact,
            clean_message,
        ),
    )
    enquiry_id = int(cur.lastrowid)
    db.commit()

    record_enquiry_event(
        business_id=int(business_id),
        product_id=product_id,
        source=effective_source,
        metadata={"enquiry_id": enquiry_id},
        conn=db,
    )
    return enquiry_id


def list_enquiries(
    business_id: int | None = None,
    owner_id: int | None = None,
    limit: int = 50,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """List submitted customer enquiries, enforcing ownership if owner_id is provided."""
    db = _resolve_conn(conn)
    if owner_id is not None and business_id is not None:
        require_business_owner(business_id, owner_id, conn=db)

    if business_id is not None:
        rows = db.execute(
            """
            SELECT eq.*, b.name AS business_name, p.name AS product_name
            FROM enquiries eq
            JOIN businesses b ON b.business_id = eq.business_id
            LEFT JOIN products p ON p.product_id = eq.product_id
            WHERE eq.business_id = ?
            ORDER BY eq.created_at DESC, eq.enquiry_id DESC
            LIMIT ?
            """,
            (int(business_id), int(limit)),
        ).fetchall()
    elif owner_id is not None:
        rows = db.execute(
            """
            SELECT eq.*, b.name AS business_name, p.name AS product_name
            FROM enquiries eq
            JOIN businesses b ON b.business_id = eq.business_id
            LEFT JOIN products p ON p.product_id = eq.product_id
            WHERE b.owner_id = ? AND b.is_seed_data = 0
            ORDER BY eq.created_at DESC, eq.enquiry_id DESC
            LIMIT ?
            """,
            (int(owner_id), int(limit)),
        ).fetchall()
    else:
        rows = db.execute(
            """
            SELECT eq.*, b.name AS business_name, p.name AS product_name
            FROM enquiries eq
            JOIN businesses b ON b.business_id = eq.business_id
            LEFT JOIN products p ON p.product_id = eq.product_id
            ORDER BY eq.created_at DESC, eq.enquiry_id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
    return [dict(r) for r in rows]
