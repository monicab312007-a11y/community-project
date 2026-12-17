"""Pandas-backed market analytics service separating real vs. sample activity."""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from typing import Any

import pandas as pd

from db.connection import DBConnection, get_db
from services.businesses import require_business_owner


def _resolve_conn(conn: DBConnection | sqlite3.Connection | None) -> Any:
    return conn if conn is not None else get_db()


def _extract_source(metadata_str: str | None) -> str:
    if not metadata_str:
        return "Live Session"
    try:
        parsed = json.loads(metadata_str)
        src = str(parsed.get("source", "live"))
        if src == "demo_seed":
            return "Sample Baseline"
        if src == "sample_preview":
            return "Sample Preview"
        return "Live Session"
    except (ValueError, TypeError):
        return "Live Session"


def _is_sample_event(metadata_str: str | None) -> bool:
    if not metadata_str:
        return False
    try:
        parsed = json.loads(metadata_str)
        return str(parsed.get("source", "live")) in ("demo_seed", "sample_preview")
    except (ValueError, TypeError):
        return False


def _date_bounds(
    date_from: date | str | None,
    date_to: date | str | None,
) -> tuple[str | None, str | None]:
    start_ts = None
    end_ts = None
    if date_from is not None:
        d_str = date_from.isoformat() if isinstance(date_from, date) else str(date_from)[:10]
        start_ts = f"{d_str} 00:00:00"
    if date_to is not None:
        d_str = date_to.isoformat() if isinstance(date_to, date) else str(date_to)[:10]
        end_ts = f"{d_str} 23:59:59"
    return start_ts, end_ts


def _business_scope_sql(
    scope: str,
    business_id: int | None,
    owner_id: int | None,
) -> tuple[list[str], list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if owner_id is not None:
        clauses.append("b.owner_id = ? AND b.is_seed_data = 0")
        params.append(int(owner_id))
    elif scope == "real":
        clauses.append("b.is_seed_data = 0 AND b.status = 'approved'")
    elif scope == "sample":
        clauses.append("b.is_seed_data = 1")

    if business_id is not None:
        clauses.append("b.business_id = ?")
        params.append(int(business_id))
    return clauses, params


def get_analytics_summary(
    date_from: date | str | None = None,
    date_to: date | str | None = None,
    business_id: int | None = None,
    owner_id: int | None = None,
    scope: str = "real",
    conn: DBConnection | sqlite3.Connection | None = None,
) -> dict[str, Any]:
    """Compute dashboard KPIs and DataFrames strictly from recorded database rows."""
    db = _resolve_conn(conn)
    if owner_id is not None and business_id is not None:
        require_business_owner(business_id, owner_id, conn=db)

    today_iso = date.today().isoformat()
    b_clauses, b_params = _business_scope_sql(scope=scope, business_id=business_id, owner_id=owner_id)
    b_where = f"WHERE {' AND '.join(b_clauses)}" if b_clauses else ""

    total_shops = int(
        db.execute(f"SELECT COUNT(*) FROM businesses b {b_where}", b_params).fetchone()[0]
    )
    total_products = int(
        db.execute(
            f"""
            SELECT COUNT(*) FROM products p
            JOIN businesses b ON b.business_id = p.business_id
            {b_where}
            """,
            b_params,
        ).fetchone()[0]
    )
    offer_clauses = list(b_clauses) + ["o.valid_from <= ?", "o.valid_to >= ?"]
    offer_params = list(b_params) + [today_str := today_iso, today_str]
    active_offers = int(
        db.execute(
            f"""
            SELECT COUNT(*) FROM offers o
            JOIN businesses b ON b.business_id = o.business_id
            WHERE {' AND '.join(offer_clauses)}
            """,
            offer_params,
        ).fetchone()[0]
    )

    start_ts, end_ts = _date_bounds(date_from, date_to)
    ev_clauses = list(b_clauses)
    ev_params = list(b_params)
    if start_ts is not None:
        ev_clauses.append("e.occurred_at >= ?")
        ev_params.append(start_ts)
    if end_ts is not None:
        ev_clauses.append("e.occurred_at <= ?")
        ev_params.append(end_ts)
    ev_where = f"WHERE {' AND '.join(ev_clauses)}" if ev_clauses else ""

    rows = db.execute(
        f"""
        SELECT
            e.event_id,
            e.event_type,
            e.business_id,
            e.product_id,
            e.offer_id,
            e.metadata,
            e.occurred_at,
            b.name AS business_name,
            b.category AS category,
            b.neighbourhood AS neighbourhood
        FROM analytics_events e
        JOIN businesses b ON b.business_id = e.business_id
        {ev_where}
        ORDER BY e.occurred_at ASC
        """,
        ev_params,
    ).fetchall()

    enq_clauses = list(b_clauses)
    enq_params = list(b_params)
    if start_ts is not None:
        enq_clauses.append("eq.created_at >= ?")
        enq_params.append(start_ts)
    if end_ts is not None:
        enq_clauses.append("eq.created_at <= ?")
        enq_params.append(end_ts)
    enq_where = f"WHERE {' AND '.join(enq_clauses)}" if enq_clauses else ""
    total_enquiries = int(
        db.execute(
            f"""
            SELECT COUNT(*) FROM enquiries eq
            JOIN businesses b ON b.business_id = eq.business_id
            {enq_where}
            """,
            enq_params,
        ).fetchone()[0]
    )

    # For real scope / owner scope, exclude any sample/seed metadata events strictly
    row_dicts = [dict(r) for r in rows]
    if scope == "real" or owner_id is not None:
        row_dicts = [r for r in row_dicts if not _is_sample_event(r.get("metadata"))]

    if not row_dicts:
        empty_df = pd.DataFrame()
        return {
            "total_shops": total_shops,
            "total_products": total_products,
            "active_offers": active_offers,
            "total_events": 0,
            "shop_views": 0,
            "product_views": 0,
            "total_views": 0,
            "offer_interactions": 0,
            "total_enquiries": total_enquiries,
            "live_events": 0,
            "seed_events": 0,
            "events_over_time": empty_df,
            "events_by_source": empty_df,
            "category_interest": empty_df,
            "business_breakdown": empty_df,
            "raw_events": empty_df,
        }

    df = pd.DataFrame(row_dicts)
    df["event_date"] = pd.to_datetime(df["occurred_at"]).dt.date.astype(str)
    df["origin"] = df["metadata"].apply(_extract_source)

    shop_views = int((df["event_type"] == "shop_view").sum())
    product_views = int((df["event_type"] == "product_view").sum())
    offer_interactions = int((df["event_type"] == "offer_interaction").sum())
    live_events = int((df["origin"] == "Live Session").sum())
    seed_events = int((df["origin"] != "Live Session").sum())

    events_over_time = (
        df.groupby(["event_date", "event_type"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
    events_by_source = (
        df.groupby(["event_date", "origin"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
    category_interest = (
        df.groupby(["category", "event_type"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )

    business_breakdown = (
        df.pivot_table(
            index=["business_id", "business_name", "category", "neighbourhood"],
            columns="event_type",
            values="event_id",
            aggfunc="count",
            fill_value=0,
        )
        .reset_index()
    )
    for col in ("shop_view", "product_view", "offer_interaction", "enquiry_submitted"):
        if col not in business_breakdown.columns:
            business_breakdown[col] = 0
    business_breakdown["total_engagement"] = (
        business_breakdown["shop_view"]
        + business_breakdown["product_view"]
        + business_breakdown["offer_interaction"]
        + business_breakdown["enquiry_submitted"]
    )
    business_breakdown = business_breakdown.sort_values(
        by="total_engagement", ascending=False
    )

    return {
        "total_shops": total_shops,
        "total_products": total_products,
        "active_offers": active_offers,
        "total_events": int(len(df)),
        "shop_views": shop_views,
        "product_views": product_views,
        "total_views": shop_views + product_views,
        "offer_interactions": offer_interactions,
        "total_enquiries": total_enquiries,
        "live_events": live_events,
        "seed_events": seed_events,
        "events_over_time": events_over_time,
        "events_by_source": events_by_source,
        "category_interest": category_interest,
        "business_breakdown": business_breakdown,
        "raw_events": df,
    }


def get_popular_products(
    limit: int = 10,
    date_from: date | str | None = None,
    date_to: date | str | None = None,
    business_id: int | None = None,
    owner_id: int | None = None,
    scope: str = "real",
    conn: DBConnection | sqlite3.Connection | None = None,
) -> pd.DataFrame:
    """Return top products ranked by product views and enquiry interactions."""
    db = _resolve_conn(conn)
    if owner_id is not None and business_id is not None:
        require_business_owner(business_id, owner_id, conn=db)

    clauses, params = _business_scope_sql(scope=scope, business_id=business_id, owner_id=owner_id)
    clauses.append("e.product_id IS NOT NULL")

    start_ts, end_ts = _date_bounds(date_from, date_to)
    if start_ts is not None:
        clauses.append("e.occurred_at >= ?")
        params.append(start_ts)
    if end_ts is not None:
        clauses.append("e.occurred_at <= ?")
        params.append(end_ts)

    where_sql = f"WHERE {' AND '.join(clauses)}"
    rows = db.execute(
        f"""
        SELECT
            e.event_type,
            e.metadata,
            p.product_id,
            p.name AS product_name,
            p.price,
            b.name AS business_name,
            b.category
        FROM analytics_events e
        JOIN products p ON p.product_id = e.product_id
        JOIN businesses b ON b.business_id = e.business_id
        {where_sql}
        """,
        params,
    ).fetchall()

    row_dicts = [dict(r) for r in rows]
    if scope == "real" or owner_id is not None:
        row_dicts = [r for r in row_dicts if not _is_sample_event(r.get("metadata"))]

    if not row_dicts:
        return pd.DataFrame()

    raw = pd.DataFrame(row_dicts)
    grouped = (
        raw.groupby(["product_id", "product_name", "price", "business_name", "category"], as_index=False)
        .agg(
            views=("event_type", lambda s: int((s == "product_view").sum())),
            offer_clicks=("event_type", lambda s: int((s == "offer_interaction").sum())),
            enquiries=("event_type", lambda s: int((s == "enquiry_submitted").sum())),
            total_interactions=("event_type", "count"),
        )
        .sort_values(by=["total_interactions", "views"], ascending=[False, False])
        .head(int(limit))
    )
    return grouped
