"""Smart Buying Advisor & Settings API routes."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from backend.app.database.seed import get_data_bundle
from backend.app.database.session import get_db
from backend.app.models.entities import CustomerScenario, FinancialAssumption, Product
from backend.app.schemas.api_schemas import AdvisorCompareRequest, AdvisorEvaluateRequest
from ai_engine.buying_advisor.engine import (
    build_three_demonstrations,
    evaluate_advisor,
    generate_scenario_pdf,
)

router = APIRouter(prefix="/api", tags=["Buying Advisor & Settings"])


@router.get("/health")
def health_check():
    return {"status": "ok", "service": "SURYA INTELLIGENCE API"}


@router.get("/settings/assumptions")
def get_assumptions(db: Session = Depends(get_db)):
    rows = db.query(FinancialAssumption).all()
    bundle = get_data_bundle()
    return {
        "assumptions": [
            {"key": r.key, "value": r.value, "unit": r.unit, "source_type": r.source_type, "description": r.description}
            for r in rows
        ],
        "data_quality_report": bundle["dq_report"],
    }


@router.get("/advisor/products")
def list_products(db: Session = Depends(get_db)):
    rows = db.query(Product).order_by(Product.category, Product.price_inr).all()
    return {
        "products": [
            {
                "sku": r.sku,
                "category": r.category,
                "product_name": r.product_name,
                "rated_va": r.rated_va,
                "rated_w": r.rated_w,
                "system_voltage_v": r.system_voltage_v,
                "wave_type": r.wave_type,
                "solar_input": r.solar_input,
                "max_pv_wp": r.max_pv_wp,
                "smart_app": r.smart_app,
                "usable_kwh": r.usable_kwh,
                "price_inr": r.price_inr,
                "description": r.description,
            }
            for r in rows
        ]
    }


@router.post("/advisor/evaluate")
def evaluate_scenario(payload: AdvisorEvaluateRequest, db: Session = Depends(get_db)):
    bundle = get_data_bundle()
    res = evaluate_advisor(payload.model_dump(), bundle["catalogue_df"], bundle["areas_by_name"])
    scenario_id = None
    if payload.save_scenario:
        sc = CustomerScenario(
            area=payload.area,
            inputs_json=payload.model_dump_json(),
            result_json=json.dumps(res),
            recommended_option=res["recommendation"]["recommended_option"],
        )
        db.add(sc)
        db.commit()
        db.refresh(sc)
        scenario_id = sc.id
    return {"scenario_id": scenario_id, **res}


@router.post("/advisor/compare")
def compare_scenarios(payload: AdvisorCompareRequest):
    bundle = get_data_bundle()
    results = [
        evaluate_advisor(sc.model_dump(), bundle["catalogue_df"], bundle["areas_by_name"])
        for sc in payload.scenarios
    ]
    return {"comparisons": results}


@router.get("/advisor/demonstrations")
def get_all_demonstrations():
    bundle = get_data_bundle()
    demos = build_three_demonstrations(bundle["features_df"], bundle["catalogue_df"], bundle["areas_by_name"])
    return {"demonstrations": demos}


@router.get("/advisor/demonstrations/{device_id}")
def get_demonstration_by_device(device_id: str):
    bundle = get_data_bundle()
    demos = build_three_demonstrations(bundle["features_df"], bundle["catalogue_df"], bundle["areas_by_name"])
    for d in demos:
        if d["device_id"] == device_id:
            return d
    raise HTTPException(status_code=404, detail=f"No demonstration configured for {device_id}")


@router.get("/advisor/report/{scenario_id}")
def get_scenario_report(scenario_id: int, db: Session = Depends(get_db)):
    sc = db.query(CustomerScenario).filter(CustomerScenario.id == scenario_id).first()
    if not sc:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")
    return {
        "scenario_id": sc.id,
        "area": sc.area,
        "created_at": sc.created_at.isoformat(),
        "inputs": json.loads(sc.inputs_json),
        "result": json.loads(sc.result_json),
    }


@router.get("/advisor/report/{scenario_id}/pdf")
def get_scenario_pdf(scenario_id: int, db: Session = Depends(get_db)):
    sc = db.query(CustomerScenario).filter(CustomerScenario.id == scenario_id).first()
    if not sc:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")
    pdf_bytes = generate_scenario_pdf(json.loads(sc.result_json))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="surya_recommendation_{scenario_id}.pdf"'},
    )
