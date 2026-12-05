"""Database seeder & cached analytics store loaded from data/processed."""

from __future__ import annotations

import json
from functools import lru_cache
import pandas as pd
from sqlalchemy.orm import Session

from backend.app.core.config import DATA_PROCESSED_DIR, DATA_REPORTS_DIR
from backend.app.database.session import Base, engine
from backend.app.models.entities import (
    Device,
    FinancialAssumption,
    Product,
    ServiceCase,
)
from ai_engine.battery_iq.rules import analyze_device_rules, evaluate_cohort_ml
from ai_engine.explanation_engine.explainer import build_service_report
from ai_engine.market_intelligence.ranking import compute_area_rankings


@lru_cache(maxsize=1)
def get_data_bundle() -> dict:
    """Load processed datasets and compute cached ML/engineering assessments."""
    devices_df = pd.read_csv(DATA_PROCESSED_DIR / "devices_cleaned.csv")
    catalogue_df = pd.read_csv(DATA_PROCESSED_DIR / "catalogue.csv")
    features_df = pd.read_csv(DATA_PROCESSED_DIR / "device_features.csv")
    monthly_df = pd.read_csv(DATA_PROCESSED_DIR / "fleet_monthly_metrics.csv")
    daily_df = pd.read_parquet(DATA_PROCESSED_DIR / "device_daily_metrics.parquet")
    areas_payload = json.loads((DATA_PROCESSED_DIR / "area_analytics.json").read_text(encoding="utf-8"))
    dq_report = json.loads((DATA_REPORTS_DIR / "data_quality_report.json").read_text(encoding="utf-8"))

    # Normal-load Home UPS median temp for peer comparison
    hu_mask = (features_df["system_type"] == "home_ups") & (
        (features_df["p95_load_w"] / features_df["rated_w"]) < 0.80
    )
    hu_normal_med_temp = float(features_df.loc[hu_mask, "mean_battery_temp_c"].median())

    ml_map = evaluate_cohort_ml(features_df)
    assessments = {}
    reports = {}
    for _, row in features_df.iterrows():
        did = row["device_id"]
        a = analyze_device_rules(row, hu_normal_med_temp, ml_map[did])
        assessments[did] = a
        reports[did] = build_service_report(a)

    area_rankings = compute_area_rankings(areas_payload["areas"], list(assessments.values()))
    areas_by_name = {a["area"]: a for a in area_rankings}

    return {
        "devices_df": devices_df,
        "catalogue_df": catalogue_df,
        "features_df": features_df,
        "monthly_df": monthly_df,
        "daily_df": daily_df,
        "dq_report": dq_report,
        "gt_benchmark": areas_payload["gt_benchmark_kwh_per_kwp_day"],
        "assessments": assessments,
        "reports": reports,
        "area_rankings": area_rankings,
        "areas_by_name": areas_by_name,
        "hu_normal_med_temp": hu_normal_med_temp,
    }


def seed_database(db: Session) -> None:
    """Create tables and idempotently seed products, devices, assumptions, and initial service cases."""
    Base.metadata.create_all(bind=engine)
    bundle = get_data_bundle()

    if db.query(Product).count() == 0:
        for _, r in bundle["catalogue_df"].iterrows():
            db.add(Product(
                sku=r["sku"],
                category=r["category"],
                product_name=r["product_name"],
                rated_va=None if pd.isna(r["rated_va"]) else float(r["rated_va"]),
                rated_w=None if pd.isna(r["rated_w"]) else float(r["rated_w"]),
                system_voltage_v=None if pd.isna(r["system_voltage_v"]) else float(r["system_voltage_v"]),
                wave_type=None if pd.isna(r["wave_type"]) else str(r["wave_type"]),
                solar_input=None if pd.isna(r["solar_input"]) else bool(r["solar_input"]),
                max_pv_wp=None if pd.isna(r["max_pv_wp"]) else float(r["max_pv_wp"]),
                smart_app=None if pd.isna(r["smart_app"]) else bool(r["smart_app"]),
                usable_kwh=None if pd.isna(r["usable_kwh"]) else float(r["usable_kwh"]),
                price_inr=int(r["price_inr"]),
                description=None if pd.isna(r["description"]) else str(r["description"]),
            ))
        db.flush()

    if db.query(Device).count() == 0:
        for _, r in bundle["devices_df"].iterrows():
            db.add(Device(
                device_id=r["device_id"],
                system_type=r["system_type"],
                model=r["model"],
                sku=r["sku"],
                rated_va=float(r["rated_va"]),
                rated_w=float(r["rated_w"]),
                system_voltage_v=None if pd.isna(r["system_voltage_v"]) else float(r["system_voltage_v"]),
                battery_chemistry=r["battery_chemistry"],
                battery_capacity_ah=None if pd.isna(r["battery_capacity_ah"]) else float(r["battery_capacity_ah"]),
                pv_capacity_wp=float(r["pv_capacity_wp"] or 0),
                output_priority=None if pd.isna(r["output_priority"]) else str(r["output_priority"]),
                charger_priority=None if pd.isna(r["charger_priority"]) else str(r["charger_priority"]),
                install_date=None if pd.isna(r["install_date"]) else str(r["install_date"]),
                battery_install_date=None if pd.isna(r["battery_install_date"]) else str(r["battery_install_date"]),
                detected_battery_replacement_date=None if pd.isna(r["detected_battery_replacement_date"]) else str(r["detected_battery_replacement_date"]),
                true_battery_age_months=None if pd.isna(r["true_battery_age_months"]) else float(r["true_battery_age_months"]),
                battery_replaced_mid_year=bool(r["battery_replaced_mid_year"]),
                area=r["area"],
                city=r["city"],
                area_type=r["area_type"],
                lat=float(r["lat"]),
                lon=float(r["lon"]),
                gateway_fw=str(r["gateway_fw"]),
                app_connected=bool(r["app_connected"]),
            ))
        db.flush()

    if db.query(FinancialAssumption).count() == 0:
        assumptions = [
            ("tariff_inr_per_kwh", "6.15", "INR/kWh", "external_reference", "Blended Bengaluru residential electricity tariff"),
            ("solar_cost_per_kwp", "42000", "INR/kWp", "catalogue", "PV-KIT-1KW rooftop panels, structure, cabling, and installation"),
            ("grid_tie_benchmark_yield", str(bundle["gt_benchmark"]), "kWh/kWp/day", "measured", "Mean daily PV yield across 4 Grid-Tie units"),
            ("subsidy_cap_inr", "78000", "INR", "external_reference", "PM Surya Ghar: ₹30k/kW first 2 kW + ₹18k 3rd kW"),
            ("inverter_efficiency", "0.85", "ratio", "engineering", "DC-to-AC backup inverter conversion efficiency"),
            ("lead_acid_life_years", "3.5", "years", "engineering", "Typical tubular lead-acid battery lifespan"),
            ("lfp_life_years", "8.0", "years", "engineering", "Typical LFP battery lifespan"),
        ]
        for k, v, u, s, d in assumptions:
            db.add(FinancialAssumption(key=k, value=v, unit=u, source_type=s, description=d))
        db.flush()

    if db.query(ServiceCase).count() == 0:
        for did, a in bundle["assessments"].items():
            rep = bundle["reports"][did]
            main_issue = a["tags"][0] if a["tags"] else "HEALTHY"
            evidence = [f["observed_behaviour"] for f in a["findings"]]
            db.add(ServiceCase(
                device_id=did,
                priority=a["priority"],
                risk_score=a["risk_score"],
                main_issue=main_issue,
                tags_json=json.dumps(a["tags"]),
                evidence_json=json.dumps(evidence),
                recommended_action=a["recommended_action"],
                call_script=rep["what_to_tell_customer"],
                status="Open" if a["priority"] in ("Critical", "High", "Medium") else "Resolved",
            ))

    db.commit()
