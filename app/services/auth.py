"""Business owner registration, authentication, and password security service."""

from __future__ import annotations

import re
from typing import Any

import bcrypt

from db.connection import DBConnection, get_db

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _resolve_conn(conn: DBConnection | None) -> DBConnection:
    return conn if conn is not None else get_db()


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12))
    return hashed.decode("utf-8")


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not password or not stored_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
    except Exception:
        return False


def normalize_email(email: str) -> str:
    return email.strip().lower()


def register_owner(
    owner_name: str,
    email: str,
    phone: str,
    password: str,
    business_name: str,
    category: str,
    neighbourhood: str,
    address: str = "",
    description: str = "",
    contact_phone: str = "",
    contact_email: str = "",
    conn: DBConnection | None = None,
) -> dict[str, Any]:
    """Register a unique business owner account and create their pending business listing."""
    db = _resolve_conn(conn)

    clean_owner = owner_name.strip()
    clean_email = normalize_email(email)
    clean_phone = phone.strip()
    clean_biz = business_name.strip()
    clean_cat = category.strip()
    clean_hood = neighbourhood.strip()
    clean_addr = address.strip()
    clean_desc = description.strip()
    biz_phone = (contact_phone or clean_phone).strip()
    biz_email = (contact_email or clean_email).strip().lower()

    if len(clean_owner) < 2:
        raise ValueError("Owner name must be at least 2 characters.")
    if not EMAIL_REGEX.match(clean_email):
        raise ValueError("Please enter a valid owner email address.")
    if len(re.sub(r"\D", "", clean_phone)) < 7:
        raise ValueError("Please enter a valid phone number (at least 7 digits).")
    if len(clean_biz) < 2:
        raise ValueError("Business name is required (at least 2 characters).")
    if not clean_cat:
        raise ValueError("Business category is required.")
    if not clean_hood:
        raise ValueError("Business neighbourhood / location is required.")
    if len(clean_desc) < 10:
        raise ValueError("Please provide a short business description (at least 10 characters).")

    pw_hash = hash_password(password)

    existing = db.execute(
        "SELECT user_id FROM users WHERE email = ?", (clean_email,)
    ).fetchone()
    if existing is not None:
        raise ValueError("An owner account with this email already exists. Please log in instead.")

    user_cur = db.execute(
        """
        INSERT INTO users (full_name, email, phone, password_hash, role, is_active)
        VALUES (?, ?, ?, ?, 'owner', 1)
        """,
        (clean_owner, clean_email, clean_phone, pw_hash),
    )
    user_id = int(user_cur.lastrowid)

    biz_cur = db.execute(
        """
        INSERT INTO businesses (
            owner_id, name, category, neighbourhood, address,
            contact_phone, contact_email, description, cover_image_url,
            status, rejection_reason, is_seed_data
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', 'pending', '', 0)
        """,
        (
            user_id,
            clean_biz,
            clean_cat,
            clean_hood,
            clean_addr,
            biz_phone,
            biz_email,
            clean_desc,
        ),
    )
    business_id = int(biz_cur.lastrowid)
    db.commit()

    return {
        "user_id": user_id,
        "business_id": business_id,
        "full_name": clean_owner,
        "email": clean_email,
        "phone": clean_phone,
        "business_name": clean_biz,
        "status": "pending",
    }


def authenticate_owner(
    email: str, password: str, conn: DBConnection | None = None
) -> dict[str, Any] | None:
    """Authenticate an owner by email and password. Returns sanitized user dict or None."""
    db = _resolve_conn(conn)
    clean_email = normalize_email(email)
    if not clean_email or not password:
        return None

    row = db.execute(
        """
        SELECT user_id, full_name, email, phone, password_hash, role, is_active, created_at
        FROM users
        WHERE email = ? AND role = 'owner'
        """,
        (clean_email,),
    ).fetchone()
    if row is None or int(row["is_active"]) != 1:
        return None
    if not verify_password(password, str(row["password_hash"])):
        return None

    biz = db.execute(
        """
        SELECT business_id, name, status
        FROM businesses
        WHERE owner_id = ? AND is_seed_data = 0
        ORDER BY business_id ASC
        LIMIT 1
        """,
        (int(row["user_id"]),),
    ).fetchone()

    return {
        "user_id": int(row["user_id"]),
        "full_name": str(row["full_name"]),
        "email": str(row["email"]),
        "phone": str(row["phone"]),
        "role": str(row["role"]),
        "business_id": int(biz["business_id"]) if biz else None,
        "business_name": str(biz["name"]) if biz else None,
        "business_status": str(biz["status"]) if biz else None,
    }


def get_owner_account(
    user_id: int, conn: DBConnection | None = None
) -> dict[str, Any] | None:
    """Fetch sanitized owner account details by user_id."""
    db = _resolve_conn(conn)
    row = db.execute(
        """
        SELECT user_id, full_name, email, phone, role, is_active, created_at
        FROM users
        WHERE user_id = ?
        """,
        (int(user_id),),
    ).fetchone()
    return dict(row) if row is not None else None
