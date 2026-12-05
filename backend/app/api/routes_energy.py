"""Energy Intelligence API routes."""

from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, HTTPException

from backend.app.core.config import DATA_PROCESSED_DIR
from backend.app.database.seed import get_data_bundle
from backend.app.schemas.api_schemas import ComplaintRequest
from ai_engine.energy_intelligence.analyzer import (
    COMPLAINT_CATEGORIES,
    compute_energy_flows,
    compute_hourly_profile,
    investigate_complaint,
)

router = APIRouter(prefix="/api/energy", tags=["Energy Intelligence"])


def _load_device_5min(device_id: str) -> pd.DataFrame:
    pq_path = DATA_PROCESSED_DIR / "clean_telemetry.parquet"
    df = pd.read_parquet(pq_path, filters=[("device_id", "==", device_id)])
    if df.empty:
        raise HTTPException(status_code=404, detail=f"Telemetry for {device_id} not found")
    return df


@router.get("/{device_id}")
def get_energy_overview(device_id: str):
    bundle = get_data_bundle()
    if device_id not in set(bundle["devices_df"]["device_id"]):
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")
    dev_row = bundle["devices_df"].set_index("device_id").loc[device_id]
    feat_row = bundle["features_df"].set_index("device_id").loc[device_id]
    tel = _load_device_5min(device_id)
    return {
        "device_id": device_id,
        "system_type": dev_row["system_type"],
        "flows": compute_energy_flows(dev_row, tel),
        "hourly_profile": compute_hourly_profile(tel),
        "complaint_categories": COMPLAINT_CATEGORIES,
        "summary": {
            "outage_hours": float(feat_row["outage_hours"]),
            "avg_daily_load_kwh": None if pd.isna(feat_row["avg_daily_load_kwh"]) else float(feat_row["avg_daily_load_kwh"]),
            "avg_daily_grid_kwh": float(feat_row["avg_daily_grid_kwh"]),
            "avg_daily_pv_kwh": None if pd.isna(feat_row["avg_daily_pv_kwh"]) else float(feat_row["avg_daily_pv_kwh"]),
        },
    }


@router.get("/{device_id}/profile")
def get_energy_profile(device_id: str):
    tel = _load_device_5min(device_id)
    return {"device_id": device_id, "hourly_profile": compute_hourly_profile(tel)}


@router.get("/{device_id}/flows")
def get_energy_flows(device_id: str):
    bundle = get_data_bundle()
    if device_id not in set(bundle["devices_df"]["device_id"]):
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")
    dev_row = bundle["devices_df"].set_index("device_id").loc[device_id]
    tel = _load_device_5min(device_id)
    return {"device_id": device_id, **compute_energy_flows(dev_row, tel)}


@router.post("/{device_id}/complaint")
def investigate_device_complaint(device_id: str, payload: ComplaintRequest):
    bundle = get_data_bundle()
    if device_id not in set(bundle["devices_df"]["device_id"]):
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found")
    dev_row = bundle["devices_df"].set_index("device_id").loc[device_id]
    feat_row = bundle["features_df"].set_index("device_id").loc[device_id]
    return investigate_complaint(dev_row, feat_row, payload.complaint)
