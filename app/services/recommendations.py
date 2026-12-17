"""Explainable rule-based promotional recommendation engine (Module H)."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from typing import Any

import pandas as pd

from db.connection import DBConnection, get_db
from services.businesses import require_business_owner

MIN_EVENTS_FOR_RECOMMENDATIONS = 3


def _resolve_conn(conn: DBConnection | sqlite3.Connection | None) -> Any:
    return conn if conn is not None else get_db()


def _is_sample_event(metadata_str: str | None) -> bool:
    if not metadata_str:
        return False
    try:
        parsed = json.loads(metadata_str)
        return str(parsed.get("source", "live")) in ("demo_seed", "sample_preview")
    except (ValueError, TypeError):
        return False


def get_recommendations_report(
    business_id: int,
    owner_id: int | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> dict[str, Any]:
    """Generate rule-based, explainable promotional suggestions for one business."""
    db = _resolve_conn(conn)
    if owner_id is not None:
        biz = require_business_owner(business_id, owner_id, conn=db)
    else:
        row = db.execute(
            "SELECT * FROM businesses WHERE business_id = ?", (int(business_id),)
        ).fetchone()
        if row is None:
            raise ValueError(f"Business {business_id} does not exist.")
        biz = dict(row)

    event_rows = db.execute(
        """
        SELECT event_id, event_type, product_id, offer_id, metadata, occurred_at
        FROM analytics_events
        WHERE business_id = ?
        """,
        (int(business_id),),
    ).fetchall()

    event_dicts = [dict(r) for r in event_rows]
    # For real businesses, exclude any sample/seed metadata events strictly
    if int(biz.get("is_seed_data", 0)) == 0:
        event_dicts = [e for e in event_dicts if not _is_sample_event(e.get("metadata"))]

    total_events = len(event_dicts)
    if total_events < MIN_EVENTS_FOR_RECOMMENDATIONS:
        return {
            "status": "insufficient_data",
            "business": biz,
            "total_events": total_events,
            "min_required": MIN_EVENTS_FOR_RECOMMENDATIONS,
            "recommendations": [],
        }

    products_rows = db.execute(
        "SELECT product_id, name, price FROM products WHERE business_id = ?",
        (int(business_id),),
    ).fetchall()
    offers_rows = db.execute(
        """
        SELECT offer_id, product_id, title, discount_type, discount_value, valid_from, valid_to
        FROM offers WHERE business_id = ?
        """,
        (int(business_id),),
    ).fetchall()

    events_df = pd.DataFrame(event_dicts)
    today = date.today()
    today_iso = today.isoformat()

    recommendations: list[dict[str, Any]] = []

    if products_rows:
        prod_df = pd.DataFrame([dict(r) for r in products_rows])
        prod_views = (
            events_df[events_df["event_type"] == "product_view"]
            .groupby("product_id")
            .size()
            .rename("views")
        )
        prod_enq = (
            events_df[events_df["event_type"] == "enquiry_submitted"]
            .groupby("product_id")
            .size()
            .rename("enquiries")
        )
        prod_df = prod_df.merge(prod_views, on="product_id", how="left")
        prod_df = prod_df.merge(prod_enq, on="product_id", how="left")
        prod_df["views"] = prod_df["views"].fillna(0).astype(int)
        prod_df["enquiries"] = prod_df["enquiries"].fillna(0).astype(int)

        avg_views = float(prod_df["views"].mean()) if len(prod_df) > 0 else 0.0

        # Rule 1: Star product
        stars = prod_df[
            (prod_df["views"] >= max(5.0, avg_views * 1.5))
        ].sort_values("views", ascending=False)
        for _, row in stars.head(2).iterrows():
            ratio = round(row["views"] / avg_views, 1) if avg_views > 0 else float(row["views"])
            recommendations.append(
                {
                    "title": f"Spotlight '{row['name']}' as a Hero Product",
                    "category": "High Performer",
                    "priority": "High",
                    "action": (
                        f"Feature '{row['name']}' (₹{row['price']:.0f}) in a combo bundle or "
                        "storefront banner to convert existing customer momentum."
                    ),
                    "rule_name": "Star Product Momentum Rule (views >= 1.5x shop average)",
                    "explanation": (
                        f"'{row['name']}' recorded {int(row['views'])} product views, which is "
                        f"{ratio}x your shop's per-product average ({avg_views:.1f} views)."
                    ),
                    "metrics": {
                        "product_views": int(row["views"]),
                        "shop_avg_views": round(avg_views, 1),
                        "enquiries": int(row["enquiries"]),
                    },
                }
            )

        # Rule 2: High views, zero enquiries -> conversion nudge
        conv_gaps = prod_df[
            (prod_df["views"] >= max(6.0, avg_views)) & (prod_df["enquiries"] == 0)
        ].sort_values("views", ascending=False)
        for _, row in conv_gaps.head(1).iterrows():
            recommendations.append(
                {
                    "title": f"Bridge the Enquiry Gap on '{row['name']}'",
                    "category": "Conversion Opportunity",
                    "priority": "High",
                    "action": (
                        f"Add an introductory 10% offer or clearer availability/delivery details "
                        f"for '{row['name']}' to turn browsers into enquiries."
                    ),
                    "rule_name": "High-View / Zero-Enquiry Rule (views >= shop avg & enquiries == 0)",
                    "explanation": (
                        f"Customers viewed '{row['name']}' {int(row['views'])} times without "
                        "submitting an enquiry yet. Adding an explicit callout or limited offer reduces hesitation."
                    ),
                    "metrics": {
                        "product_views": int(row["views"]),
                        "enquiries": 0,
                    },
                }
            )

        # Rule 3: Low-visibility / hidden gem products
        if avg_views >= 2.0:
            low_vis = prod_df[
                prod_df["views"] <= max(2.0, avg_views * 0.45)
            ].sort_values("views", ascending=True)
            for _, row in low_vis.head(1).iterrows():
                recommendations.append(
                    {
                        "title": f"Boost Discovery for '{row['name']}'",
                        "category": "Visibility Boost",
                        "priority": "Medium",
                        "action": (
                            f"Pair '{row['name']}' with a small flat discount or bundle it with your "
                            "most-viewed item so nearby shoppers notice it."
                        ),
                        "rule_name": "Low-Visibility Product Rule (views <= 45% of shop average)",
                        "explanation": (
                            f"'{row['name']}' only received {int(row['views'])} views compared to "
                            f"the shop average of {avg_views:.1f} views."
                        ),
                        "metrics": {
                            "product_views": int(row["views"]),
                            "shop_avg_views": round(avg_views, 1),
                        },
                    }
                )

    active_offers = []
    for r in offers_rows:
        item = dict(r)
        vf = str(item["valid_from"])[:10]
        vt = str(item["valid_to"])[:10]
        item["valid_from"] = vf
        item["valid_to"] = vt
        if vf <= today_iso <= vt:
            active_offers.append(item)

    if not active_offers and products_rows:
        recommendations.append(
            {
                "title": "Launch Your First Active Neighbourhood Offer",
                "category": "Promotion Starter",
                "priority": "High",
                "action": (
                    "Create a 10%-15% weekend or student offer in your Owner Dashboard so your shop "
                    "appears in the Landing Page Featured Offers strip."
                ),
                "rule_name": "No Active Offers Rule (active_offers == 0)",
                "explanation": (
                    f"{biz['name']} currently has {len(products_rows)} listed product(s) but "
                    "0 active promotional offers."
                ),
                "metrics": {"active_offers": 0, "products_listed": len(products_rows)},
            }
        )
    elif active_offers:
        offer_clicks = (
            events_df[events_df["event_type"] == "offer_interaction"]
            .groupby("offer_id")
            .size()
            .to_dict()
        )
        ranked_offers = sorted(
            active_offers,
            key=lambda o: offer_clicks.get(o["offer_id"], 0),
            reverse=True,
        )
        top_offer = ranked_offers[0]
        top_clicks = int(offer_clicks.get(top_offer["offer_id"], 0))
        if top_clicks >= 3:
            recommendations.append(
                {
                    "title": f"Replicate Winning Offer: '{top_offer['title']}'",
                    "category": "Offer Momentum",
                    "priority": "Medium",
                    "action": (
                        "Customers are actively engaging with this discount format. Consider extending "
                        "its dates or creating a similar deal for a complementary item."
                    ),
                    "rule_name": "High-Engagement Offer Rule (offer_interactions >= 3)",
                    "explanation": (
                        f"'{top_offer['title']}' recorded {top_clicks} customer offer clicks/interactions."
                    ),
                    "metrics": {"offer_interactions": top_clicks},
                }
            )

        soon_cutoff = (today + timedelta(days=5)).isoformat()
        for off in active_offers:
            if off["valid_to"] <= soon_cutoff:
                recommendations.append(
                    {
                        "title": f"Renew Expiring Offer: '{off['title']}'",
                        "category": "Urgency & Retention",
                        "priority": "Medium",
                        "action": (
                            f"This offer ends on {off['valid_to']}. Extend the end date in your Owner Dashboard "
                            "if stock allows, or highlight 'Ending Soon' to customers."
                        ),
                        "rule_name": "Expiring Soon Rule (valid_to within 5 days)",
                        "explanation": (
                            f"Offer '{off['title']}' expires on {off['valid_to']} (within 5 days) "
                            f"and has {int(offer_clicks.get(off['offer_id'], 0))} recorded interactions."
                        ),
                        "metrics": {
                            "valid_to": off["valid_to"],
                            "offer_interactions": int(offer_clicks.get(off["offer_id"], 0)),
                        },
                    }
                )
                break

    if not recommendations:
        recommendations.append(
            {
                "title": "Maintain Steady Visibility with Weekly Product Updates",
                "category": "General Guidance",
                "priority": "Low",
                "action": (
                    "Keep product prices and descriptions fresh and encourage nearby customers "
                    "to submit enquiries directly from your Shop Profile."
                ),
                "rule_name": "Baseline Activity Rule",
                "explanation": (
                    f"{biz['name']} has balanced activity ({total_events} recorded events) without "
                    "extreme spikes or expiring offers right now."
                ),
                "metrics": {"total_events": total_events},
            }
        )

    return {
        "status": "ready",
        "business": biz,
        "total_events": total_events,
        "min_required": MIN_EVENTS_FOR_RECOMMENDATIONS,
        "recommendations": recommendations,
    }


def get_recommendations(
    business_id: int,
    owner_id: int | None = None,
    conn: DBConnection | sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Return list of promotional recommendations for a business."""
    return get_recommendations_report(business_id, owner_id=owner_id, conn=conn)["recommendations"]
