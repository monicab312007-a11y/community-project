"""Product catalogue CRUD service with backend ownership enforcement."""

from __future__ import annotations

import base64
import sqlite3
from typing import Any

from db.connection import DBConnection, get_db
from services.businesses import require_business_owner

MAX_IMAGE_BYTES = 1_500_000
ALLOWED_IMAGE_MIME = {
    "image/png": "image/png",
    "image/jpeg": "image/jpeg",
    "image/jpg": "image/jpeg",
    "image/webp": "image/webp",
}


def _resolve_conn(conn: DBConnection | sqlite3.Connection | None) -> Any:
    return conn if conn is not None else get_db()


def encode_uploaded_image(file_bytes: bytes, mime_type: str) -> str:
    """Validate and encode an uploaded product image as a persistent data URI."""
    norm_mime = ALLOWED_IMAGE_MIME.get((mime_type or "").lower().strip())
    if not norm_mime:
        raise ValueError("Unsupported image format. Please upload a PNG, JPG, or WEBP image.")
    if not file_bytes:
        raise ValueError("Uploaded image file is empty.")
    if len(file_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Image size must be 1.5 MB or smaller.")
    b64 = base64.b64encode(file_bytes).decode("ascii")
    return f"data:{norm_mime};base64,{b64}"


def list_products(
    business_id: int | None = None,
    owner_id: int | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """List products, verifying ownership if owner_id is supplied."""
    db = _resolve_conn(conn)
    if owner_id is not None and business_id is not None:
        require_business_owner(business_id, owner_id, conn=db)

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
    elif owner_id is not None:
        rows = db.execute(
            """
            SELECT p.*, b.name AS business_name
            FROM products p
            JOIN businesses b ON b.business_id = p.business_id
            WHERE b.owner_id = ? AND b.is_seed_data = 0
            ORDER BY p.product_id DESC
            """,
            (int(owner_id),),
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
    product_id: int,
    conn: DBConnection | sqlite3.Connection | None = None,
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
    owner_id: int | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> int:
    """Create a new product under a business, enforcing ownership if owner_id is given."""
    db = _resolve_conn(conn)
    if owner_id is not None:
        require_business_owner(business_id, owner_id, conn=db)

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
    owner_id: int | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
    **fields: Any,
) -> bool:
    """Update allowed fields on a product after verifying ownership."""
    db = _resolve_conn(conn)
    existing = get_product(product_id, conn=db)
    if existing is None:
        return False

    if owner_id is not None:
        require_business_owner(int(existing["business_id"]), owner_id, conn=db)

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
    product_id: int,
    owner_id: int | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> bool:
    """Delete a product by ID after verifying ownership."""
    db = _resolve_conn(conn)
    existing = get_product(product_id, conn=db)
    if existing is None:
        return False

    if owner_id is not None:
        require_business_owner(int(existing["business_id"]), owner_id, conn=db)

    cur = db.execute("DELETE FROM products WHERE product_id = ?", (int(product_id),))
    db.commit()
    return cur.rowcount > 0
