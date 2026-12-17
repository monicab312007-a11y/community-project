"""Administrator authentication and business listing moderation service."""

from __future__ import annotations

import hmac
from typing import Any

import bcrypt

from db.connection import DBConnection, get_db, get_secret

ALLOWED_BUSINESS_STATUSES = ("pending", "approved", "rejected", "suspended")


def _resolve_conn(conn: DBConnection | None) -> DBConnection:
    return conn if conn is not None else get_db()


def _get_admin_config() -> tuple[str | None, str | None, str | None]:
    username = get_secret("ADMIN_USERNAME") or get_secret("LOCALBIZ_ADMIN_USERNAME")
    pw_hash = get_secret("ADMIN_PASSWORD_HASH") or get_secret("LOCALBIZ_ADMIN_PASSWORD_HASH")
    pw_plain = get_secret("ADMIN_PASSWORD") or get_secret("LOCALBIZ_ADMIN_PASSWORD")
    return username, pw_hash, pw_plain


def is_admin_configured() -> bool:
    """Return True only when administrator credentials are set via secrets/environment."""
    username, pw_hash, pw_plain = _get_admin_config()
    return bool(username and (pw_hash or pw_plain))


def verify_admin_credentials(username: str, password: str) -> bool:
    """Verify administrator username and password against configured secrets."""
    cfg_user, cfg_hash, cfg_plain = _get_admin_config()
    if not cfg_user or not (cfg_hash or cfg_plain):
        return False
    if not hmac.compare_digest(username.strip(), cfg_user):
        return False
    if cfg_hash:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), cfg_hash.encode("utf-8"))
        except Exception:
            return False
    assert cfg_plain is not None
    return hmac.compare_digest(password, cfg_plain)


def list_businesses_for_admin(
    status_filter: str | None = None,
    conn: DBConnection | None = None,
) -> list[dict[str, Any]]:
    """List real registered businesses with owner contact details for admin review."""
    db = _resolve_conn(conn)
    clauses = ["b.is_seed_data = 0"]
    params: list[Any] = []
    if status_filter and status_filter != "All":
        clauses.append("b.status = ?")
        params.append(status_filter)

    where_sql = f"WHERE {' AND '.join(clauses)}"
    rows = db.execute(
        f"""
        SELECT
            b.*,
            u.full_name AS owner_name,
            u.email AS owner_email,
            u.phone AS owner_phone,
            (SELECT COUNT(*) FROM products p WHERE p.business_id = b.business_id) AS product_count,
            (SELECT COUNT(*) FROM offers o WHERE o.business_id = b.business_id) AS offer_count,
            (SELECT COUNT(*) FROM enquiries eq WHERE eq.business_id = b.business_id) AS enquiry_count
        FROM businesses b
        LEFT JOIN users u ON u.user_id = b.owner_id
        {where_sql}
        ORDER BY
            CASE b.status
                WHEN 'pending' THEN 1
                WHEN 'approved' THEN 2
                WHEN 'suspended' THEN 3
                ELSE 4
            END,
            b.created_at DESC,
            b.business_id DESC
        """,
        params,
    ).fetchall()
    return [dict(r) for r in rows]


def set_business_status(
    business_id: int,
    new_status: str,
    reason: str = "",
    conn: DBConnection | None = None,
) -> bool:
    """Approve, reject, or suspend a real registered business."""
    db = _resolve_conn(conn)
    if new_status not in ALLOWED_BUSINESS_STATUSES:
        raise ValueError(f"Invalid status '{new_status}'.")

    row = db.execute(
        "SELECT business_id, is_seed_data FROM businesses WHERE business_id = ?",
        (int(business_id),),
    ).fetchone()
    if row is None:
        return False
    if int(row["is_seed_data"]) == 1:
        raise ValueError("Sample demonstration shops cannot be modified by moderation actions.")

    clean_reason = reason.strip() if new_status in ("rejected", "suspended") else ""
    db.execute(
        """
        UPDATE businesses
        SET status = ?, rejection_reason = ?, updated_at = CURRENT_TIMESTAMP
        WHERE business_id = ? AND is_seed_data = 0
        """,
        (new_status, clean_reason, int(business_id)),
    )
    db.commit()
    return True


def get_admin_summary(conn: DBConnection | None = None) -> dict[str, int]:
    """Return moderation counts for real community businesses and owners."""
    db = _resolve_conn(conn)
    rows = db.execute(
        """
        SELECT status, COUNT(*) AS cnt
        FROM businesses
        WHERE is_seed_data = 0
        GROUP BY status
        """
    ).fetchall()
    counts = {s: 0 for s in ALLOWED_BUSINESS_STATUSES}
    for r in rows:
        counts[str(r["status"])] = int(r["cnt"])

    owner_count = int(
        db.execute("SELECT COUNT(*) FROM users WHERE role = 'owner'").fetchone()[0]
    )
    real_enquiries = int(
        db.execute(
            """
            SELECT COUNT(*) FROM enquiries eq
            JOIN businesses b ON b.business_id = eq.business_id
            WHERE b.is_seed_data = 0
            """
        ).fetchone()[0]
    )
    return {
        "pending": counts["pending"],
        "approved": counts["approved"],
        "rejected": counts["rejected"],
        "suspended": counts["suspended"],
        "total_real_businesses": sum(counts.values()),
        "total_owners": owner_count,
        "real_enquiries": real_enquiries,
    }
