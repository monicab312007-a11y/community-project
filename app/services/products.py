"""Product catalogue CRUD service (Module D)."""

from __future__ import annotations

import sqlite3
from typing import Any

from db.connection import get_db


def _resolve_conn(conn: sqlite3.Connection | None) -> sqlite3.Connection:
    return conn if conn is not None else get_db()


def list_products(
    business_id: int | None = None, conn: sqlite3.Connection | None = None
) -> list[dict[str, Any]]:
    """List products, optionally filtered by business_id."""
    db = _resolve_conn(conn)
    if business_id is not None:
        rows = db.execute(
            """
            SELECT p.*, b.name AS business_name
            FROM products p
            JOIN businesses b ON b.business_id = p.business_id
            WHERE p.business_id = ?
            ORDER BY p.product_id DESC
            """,
            (int(business_id),),
        ).fetchall()
    else:
        rows = db.execute(
            """
            SELECT p.*, b.name AS business_name
            FROM products p
            JOIN businesses b ON b.business_id = p.business_id
            ORDER BY p.product_id DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_product(
    product_id: int, conn: sqlite3.Connection | None = None
) -> dict[str, Any] | None:
    """Fetch a single product by ID."""
    db = _resolve_conn(conn)
    row = db.execute(
        "SELECT * FROM products WHERE product_id = ?",
        (int(product_id),),
    ).fetchone()
    return dict(row) if row is not None else None


def create_product(
    business_id: int,
    name: str,
    price: float,
    description: str = "",
    image_url: str = "",
    conn: sqlite3.Connection | None = None,
) -> int:
    """Create a new product under a business with validation."""
    db = _resolve_conn(conn)
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Product name is required.")
    numeric_price = float(price)
    if numeric_price <= 0:
        raise ValueError("Product price must be greater than 0.")

    cur = db.execute(
        """
        INSERT INTO products (
            business_id, name, description, price, image_url, is_seed_data
        ) VALUES (?, ?, ?, ?, ?, 0)
        """,
        (int(business_id), clean_name, description.strip(), numeric_price, image_url.strip()),
    )
    db.commit()
    return int(cur.lastrowid)


def update_product(
    product_id: int,
    conn: sqlite3.Connection | None = None,
    **fields: Any,
) -> bool:
    """Update allowed fields on an existing product."""
    db = _resolve_conn(conn)
    existing = get_product(product_id, conn=db)
    if existing is None:
        return False

    name = str(fields.get("name", existing["name"])).strip()
    if not name:
        raise ValueError("Product name cannot be empty.")

    price = float(fields.get("price", existing["price"]))
    if price <= 0:
        raise ValueError("Product price must be greater than 0.")

    description = str(fields.get("description", existing["description"] or "")).strip()
    image_url = str(fields.get("image_url", existing["image_url"] or "")).strip()

    db.execute(
        """
        UPDATE products
        SET name = ?, description = ?, price = ?, image_url = ?, updated_at = CURRENT_TIMESTAMP
        WHERE product_id = ?
        """,
        (name, description, price, image_url, int(product_id)),
    )
    db.commit()
    return True


def delete_product(
    product_id: int, conn: sqlite3.Connection | None = None
) -> bool:
    """Delete a product by ID."""
    db = _resolve_conn(conn)
    cur = db.execute("DELETE FROM products WHERE product_id = ?", (int(product_id),))
    db.commit()
    return cur.rowcount > 0
