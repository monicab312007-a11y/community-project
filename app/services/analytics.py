"""Pandas-backed market analytics service (Module G)."""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from typing import Any

import pandas as pd

from db.connection import get_db


def _resolve_conn(conn: sqlite3.Connection | None) -> sqlite3.Connection:
    return conn if conn is not None else get_db()


def _extract_source(metadata_str: str | None) -> str:
    if not metadata_str:
        return "live"
    try:
        parsed = json.loads(metadata_str)
        src = str(parsed.get("source", "live"))
        return "Demo Baseline" if src == "demo_seed" else "Live Session"
    except (ValueError, TypeError):
        return "Live Session"


def get_analytics_summary(
    date_from: date | str | None = None,
    date_to: date | str | None = None,
    business_id: int | None = None,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any]:
    """Compute dashboard KPIs and DataFrames strictly from recorded SQLite rows."""
    db = _resolve_conn(conn)
    today_iso = date.today().isoformat()

    total_shops = int(db.execute("SELECT COUNT(*) FROM businesses").fetchone()[0])
    total_products = int(
        db.execute(
            "SELECT COUNT(*) FROM products"
            + (" WHERE business_id = ?" if business_id is not None else ""),
            (int(business_id),) if business_id is not None else (),
        ).fetchone()[0]
    )
    active_offers = int(
        db.execute(
            "SELECT COUNT(*) FROM offers WHERE valid_from <= ? AND valid_to >= ?"
            + (" AND business_id = ?" if business_id is not None else ""),
            (today_iso, today_iso, int(business_id))
            if business_id is not None
            else (today_iso, today_iso),
        ).fetchone()[0]
    )

    clauses: list[str] = []
    params: list[Any] = []
    if date_from is not None:
        clauses.append("DATE(e.occurred_at) >= ?")
        params.append(date_from.isoformat() if isinstance(date_from, date) else str(date_from))
    if date_to is not None:
        clauses.append("DATE(e.occurred_at) <= ?")
        params.append(date_to.isoformat() if isinstance(date_to, date) else str(date_to))
    if business_id is not None:
        clauses.append("e.business_id = ?")
        params.append(int(business_id))

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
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
        {where_sql}
        ORDER BY e.occurred_at ASC
        """,
        params,
    ).fetchall()

    enq_clauses: list[str] = []
    enq_params: list[Any] = []
    if date_from is not None:
        enq_clauses.append("DATE(created_at) >= ?")
        enq_params.append(date_from.isoformat() if isinstance(date_from, date) else str(date_from))
    if date_to is not None:
        enq_clauses.append("DATE(created_at) <= ?")
        enq_params.append(date_to.isoformat() if isinstance(date_to, date) else str(date_to))
    if business_id is not None:
        enq_clauses.append("business_id = ?")
        enq_params.append(int(business_id))
    enq_where = f"WHERE {' AND '.join(enq_clauses)}" if enq_clauses else ""
    total_enquiries = int(
        db.execute(f"SELECT COUNT(*) FROM enquiries {enq_where}", enq_params).fetchone()[0]
    )

    if not rows:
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

    df = pd.DataFrame([dict(r) for r in rows])
    df["event_date"] = pd.to_datetime(df["occurred_at"]).dt.date.astype(str)
    df["origin"] = df["metadata"].apply(_extract_source)

    shop_views = int((df["event_type"] == "shop_view").sum())
    product_views = int((df["event_type"] == "product_view").sum())
    offer_interactions = int((df["event_type"] == "offer_interaction").sum())
    live_events = int((df["origin"] == "Live Session").sum())
    seed_events = int((df["origin"] == "Demo Baseline").sum())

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
    conn: sqlite3.Connection | None = None,
) -> pd.DataFrame:
    """Return top products ranked by product views and enquiry interactions."""
    db = _resolve_conn(conn)
    clauses = ["e.product_id IS NOT NULL"]
    params: list[Any] = []

    if date_from is not None:
        clauses.append("DATE(e.occurred_at) >= ?")
        params.append(date_from.isoformat() if isinstance(date_from, date) else str(date_from))
    if date_to is not None:
        clauses.append("DATE(e.occurred_at) <= ?")
        params.append(date_to.isoformat() if isinstance(date_to, date) else str(date_to))
    if business_id is not None:
        clauses.append("e.business_id = ?")
        params.append(int(business_id))

    where_sql = f"WHERE {' AND '.join(clauses)}"
    rows = db.execute(
        f"""
        SELECT
            p.product_id,
            p.name AS product_name,
            p.price,
            b.name AS business_name,
            b.category,
            SUM(CASE WHEN e.event_type = 'product_view' THEN 1 ELSE 0 END) AS views,
            SUM(CASE WHEN e.event_type = 'offer_interaction' THEN 1 ELSE 0 END) AS offer_clicks,
            SUM(CASE WHEN e.event_type = 'enquiry_submitted' THEN 1 ELSE 0 END) AS enquiries,
            COUNT(*) AS total_interactions
        FROM analytics_events e
        JOIN products p ON p.product_id = e.product_id
        JOIN businesses b ON b.business_id = e.business_id
        {where_sql}
        GROUP BY p.product_id, p.name, p.price, b.name, b.category
        ORDER BY total_interactions DESC, views DESC
        LIMIT ?
        """,
        params + [int(limit)],
    ).fetchall()

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame([dict(r) for r in rows])
