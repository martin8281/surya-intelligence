"""Market Intelligence API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.app.database.seed import get_data_bundle
from ai_engine.market_intelligence.ranking import FORMULA_WEIGHTS

router = APIRouter(prefix="/api/market", tags=["Market Intelligence"])


@router.get("/areas")
def list_areas():
    bundle = get_data_bundle()
    return {
        "areas": bundle["area_rankings"],
        "sample_caveat": "Connected fleet contains 3-7 units per Bengaluru area (54 total); strong directional signal, not a full market survey. Dealer sales data was not provided.",
    }


@router.get("/areas/{area}")
def get_area_detail(area: str):
    bundle = get_data_bundle()
    a = bundle["areas_by_name"].get(area)
    if not a:
        raise HTTPException(status_code=404, detail=f"Area '{area}' not found")
    devices = [
        u for u in bundle["assessments"].values() if u["area"] == area
    ]
    return {"area": a, "devices": devices}


@router.get("/rankings")
def get_area_rankings():
    bundle = get_data_bundle()
    return {
        "formula_weights": FORMULA_WEIGHTS,
        "rankings": bundle["area_rankings"],
    }


@router.get("/recommendations")
def get_area_recommendations():
    bundle = get_data_bundle()
    recs = [
        {
            "area": a["area"],
            "tier": a["tier"],
            "opportunity_score": a["opportunity_score"],
            "recommended_product": a["recommended_product"],
            "why_suitable": a["why_suitable"],
            "supporting_evidence": a["supporting_evidence"],
            "limitations": a["limitations"],
        }
        for a in bundle["area_rankings"]
    ]
    return {"recommendations": recs}
