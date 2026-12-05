"""Battery IQ API routes."""

from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from backend.app.database.seed import get_data_bundle

router = APIRouter(prefix="/api/battery", tags=["Battery IQ"])


@router.get("/{device_id}")
def get_battery_iq(device_id: str):
    bundle = get_data_bundle()
    if device_id not in bundle["assessments"]:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")

    dev = bundle["devices_df"].set_index("device_id").loc[device_id]
    feat = bundle["features_df"].set_index("device_id").loc[device_id]
    assess = bundle["assessments"][device_id]

    metrics = {
        "battery_chemistry": dev["battery_chemistry"],
        "battery_capacity_ah": None if pd.isna(dev["battery_capacity_ah"]) else float(dev["battery_capacity_ah"]),
        "battery_age_months": None if pd.isna(feat["battery_age_months"]) else float(feat["battery_age_months"]),
        "battery_replaced_mid_year": bool(dev["battery_replaced_mid_year"]),
        "detected_replacement_date": None if pd.isna(dev["detected_battery_replacement_date"]) else str(dev["detected_battery_replacement_date"]),
        "daily_dod_pct": None if pd.isna(feat["daily_dod_pct"]) else float(feat["daily_dod_pct"]),
        "mean_battery_temp_c": None if pd.isna(feat["mean_battery_temp_c"]) else float(feat["mean_battery_temp_c"]),
        "latest_soh_pct": None if pd.isna(feat["latest_soh_pct"]) else float(feat["latest_soh_pct"]),
        "soh_slope_per_month": None if pd.isna(feat["soh_slope_per_month"]) else float(feat["soh_slope_per_month"]),
        "mean_cell_imbalance_mv": None if pd.isna(feat["mean_cell_imbalance_mv"]) else float(feat["mean_cell_imbalance_mv"]),
        "latest_cycle_count": None if pd.isna(feat["latest_cycle_count"]) else int(feat["latest_cycle_count"]),
    }

    return {
        "device_id": device_id,
        "system_type": dev["system_type"],
        "sku": dev["sku"],
        "area": dev["area"],
        "gateway_fw": str(dev["gateway_fw"]),
        "rated_w": float(dev["rated_w"]),
        "metrics": metrics,
        "assessment": assess,
        "field_guide": {
            "soh": "State of Health (%) from BMS on LFP units; lead-acid units do not report SOH.",
            "soc": "State of Charge (%) remaining battery capacity.",
            "dod": "Daily Depth of Discharge (%) = daily max SOC minus daily min SOC.",
            "cell_imbalance": "Voltage spread (mV) between highest and lowest cell; >45 mV warns, ~120 mV trips E04.",
            "fault_codes": "E01 Overload, E02 Over-temp, E03 Low-battery shutdown, E04 Cell imbalance, E05 Mains out of range, E06 Sensor.",
        },
    }


@router.get("/{device_id}/trends")
def get_battery_trends(
    device_id: str,
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
):
    bundle = get_data_bundle()
    daily = bundle["daily_df"]
    sub = daily[daily["device_id"] == device_id].copy()
    if sub.empty:
        raise HTTPException(status_code=404, detail=f"No battery trends for {device_id}")
    if start_date:
        sub = sub[sub["date"] >= start_date]
    if end_date:
        sub = sub[sub["date"] <= end_date]
    sub = sub.sort_values("date")
    rows = [
        {k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in r.items()}
        for r in sub.to_dict(orient="records")
    ]
    return {"device_id": device_id, "trends": rows}


@router.get("/{device_id}/faults")
def get_battery_faults(device_id: str):
    bundle = get_data_bundle()
    feat_df = bundle["features_df"]
    if device_id not in set(feat_df["device_id"]):
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")
    row = feat_df.set_index("device_id").loc[device_id]
    daily = bundle["daily_df"]
    sub = daily[daily["device_id"] == device_id].sort_values("date")
    fault_days = sub[(sub["e01_count"] + sub["e03_count"] + sub["e04_count"] + sub["e05_count"]) > 0]
    timeline = [
        {
            "date": r["date"],
            "E01": int(r["e01_count"]),
            "E03": int(r["e03_count"]),
            "E04": int(r["e04_count"]),
            "E05": int(r["e05_count"]),
        }
        for _, r in fault_days.iterrows()
    ]
    return {
        "device_id": device_id,
        "reports_faults": bool(row["reports_faults"]),
        "summary": {
            "E01": None if pd.isna(row["fault_E01"]) else int(row["fault_E01"]),
            "E03": None if pd.isna(row["fault_E03"]) else int(row["fault_E03"]),
            "E04_full_year": None if pd.isna(row["fault_E04"]) else int(row["fault_E04"]),
            "E04_current_battery": None if pd.isna(row["fault_E04_current_battery"]) else int(row["fault_E04_current_battery"]),
            "E05": None if pd.isna(row["fault_E05"]) else int(row["fault_E05"]),
        },
        "timeline": timeline,
    }
