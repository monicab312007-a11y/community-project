"""Analytics event tracking service (Module F)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from db.connection import DBConnection, get_db


def _resolve_conn(conn: DBConnection | sqlite3.Connection | None) -> Any:
    return conn if conn is not None else get_db()


def _infer_source(db: Any, business_id: int, explicit_source: str | None) -> str:
    if explicit_source:
        return explicit_source
    row = db.execute(
        "SELECT is_seed_data FROM businesses WHERE business_id = ?",
        (int(business_id),),
    ).fetchone()
    if row is not None and int(row["is_seed_data"]) == 1:
        return "sample_preview"
    return "live"


def record_view(
    business_id: int,
    product_id: int | None = None,
    source: str | None = None,
    metadata: dict[str, Any] | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> int:
    """Record a shop_view or product_view event in analytics_events."""
    db = _resolve_conn(conn)
    event_type = "product_view" if product_id is not None else "shop_view"
    payload = {"source": _infer_source(db, business_id, source)}
    if metadata:
        payload.update(metadata)

    cur = db.execute(
        """
        INSERT INTO analytics_events (
            event_type, business_id, product_id, offer_id, metadata
        ) VALUES (?, ?, ?, NULL, ?)
        """,
        (
            event_type,
            int(business_id),
            int(product_id) if product_id is not None else None,
            json.dumps(payload),
        ),
    )
    db.commit()
    return int(cur.lastrowid)


def record_offer_interaction(
    offer_id: int,
    interaction_type: str = "offer_click",
    source: str | None = None,
    metadata: dict[str, Any] | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> int:
    """Record an offer_interaction event linked to the offer's business and optional product."""
    db = _resolve_conn(conn)
    row = db.execute(
        """
        SELECT o.business_id, o.product_id, b.is_seed_data
        FROM offers o
        JOIN businesses b ON b.business_id = o.business_id
        WHERE o.offer_id = ?
        """,
        (int(offer_id),),
    ).fetchone()
    if row is None:
        raise ValueError(f"Offer {offer_id} does not exist.")

    eff_source = source or ("sample_preview" if int(row["is_seed_data"]) == 1 else "live")
    payload = {"source": eff_source, "interaction_type": interaction_type}
    if metadata:
        payload.update(metadata)

    cur = db.execute(
        """
        INSERT INTO analytics_events (
            event_type, business_id, product_id, offer_id, metadata
        ) VALUES ('offer_interaction', ?, ?, ?, ?)
        """,
        (
            int(row["business_id"]),
            int(row["product_id"]) if row["product_id"] is not None else None,
            int(offer_id),
            json.dumps(payload),
        ),
    )
    db.commit()
    return int(cur.lastrowid)


def record_enquiry_event(
    business_id: int,
    product_id: int | None = None,
    source: str | None = None,
    metadata: dict[str, Any] | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> int:
    """Record an enquiry_submitted event in analytics_events."""
    db = _resolve_conn(conn)
    payload = {"source": _infer_source(db, business_id, source)}
    if metadata:
        payload.update(metadata)

    cur = db.execute(
        """
        INSERT INTO analytics_events (
            event_type, business_id, product_id, offer_id, metadata
        ) VALUES ('enquiry_submitted', ?, ?, NULL, ?)
        """,
        (
            int(business_id),
            int(product_id) if product_id is not None else None,
            json.dumps(payload),
        ),
    )
    db.commit()
    return int(cur.lastrowid)


def list_recent_events(
    business_id: int | None = None,
    limit: int = 50,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Return recent analytics events, optionally filtered by business_id."""
    db = _resolve_conn(conn)
    if business_id is not None:
        rows = db.execute(
            """
            SELECT e.*, b.name AS business_name, p.name AS product_name, o.title AS offer_title
            FROM analytics_events e
            JOIN businesses b ON b.business_id = e.business_id
            LEFT JOIN products p ON p.product_id = e.product_id
            LEFT JOIN offers o ON o.offer_id = e.offer_id
            WHERE e.business_id = ?
            ORDER BY e.occurred_at DESC, e.event_id DESC
            LIMIT ?
            """,
            (int(business_id), int(limit)),
        ).fetchall()
    else:
        rows = db.execute(
            """
            SELECT e.*, b.name AS business_name, p.name AS product_name, o.title AS offer_title
            FROM analytics_events e
            JOIN businesses b ON b.business_id = e.business_id
            LEFT JOIN products p ON p.product_id = e.product_id
            LEFT JOIN offers o ON o.offer_id = e.offer_id
            ORDER BY e.occurred_at DESC, e.event_id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
    return [dict(r) for r in rows]
