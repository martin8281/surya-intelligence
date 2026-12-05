"""Unit and integration tests for SURYA INTELLIGENCE data pipeline, AI engines, and FastAPI backend."""

from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from data_pipeline.gateway_normalization import map_fw1_fault, normalize_fw1_frame
from data_pipeline.validation import validate_frame
from ai_engine.buying_advisor.engine import calc_backup_minutes, calc_subsidy_inr
from backend.app.main import app


def test_gateway_1x_normalization():
    raw = pd.DataFrame([
        {
            "ts": 1746037800,  # 2025-05-01 00:00:00 IST
            "unit": "SV0001",
            "state": "CHG",
            "soc": 85.0,
            "vbat": 13.4,
            "ibat": 10.5,  # + in 1.x = charging
            "tbat": 86.0,  # 86 F = 30.0 C
            "vac_in": 230.0,
            "p_out": 200,
            "p_grid": 350,
            "p_pv": 0,
            "soh": 95.0,
            "dv_cell": 15,
            "err": 1.0,
            "cyc": 100,
        },
        {
            "ts": 1746038100,
            "unit": "SV0001",
            "state": "DSG",
            "soc": 255.0,
            "vbat": 12.6,
            "ibat": -12.0,
            "tbat": -40.0,
            "vac_in": 0.0,
            "p_out": 300,
            "p_grid": 0,
            "p_pv": 0,
            "soh": 95.0,
            "dv_cell": 20,
            "err": None,
            "cyc": 100,
        },
    ])
    norm, meta = normalize_fw1_frame(raw)
    val, vmeta = validate_frame(norm)

    assert norm.loc[0, "device_id"] == "SV-0001"
    assert str(norm.loc[0, "timestamp"]) == "2025-05-01 00:00:00"
    assert norm.loc[0, "battery_status"] == "charging"
    assert norm.loc[0, "battery_current_a"] == -10.5
    assert norm.loc[0, "battery_temp_c"] == 30.0
    assert norm.loc[0, "fault_code"] == "E01"

    assert meta["sentinel_temp_blanked"] == 1
    assert pd.isna(val.loc[1, "battery_temp_c"])
    assert pd.isna(val.loc[1, "battery_soc_pct"])
    assert vmeta["soc_over_100_blanked"] == 1
    assert map_fw1_fault(0.0) == "E00"
    assert map_fw1_fault(None) is None


def test_advisor_math_helpers():
    assert calc_subsidy_inr(1.0) == 30000
    assert calc_subsidy_inr(2.0) == 60000
    assert calc_subsidy_inr(3.0) == 78000
    assert calc_subsidy_inr(5.0) == 78000
    assert calc_subsidy_inr(3.0, eligible=False) == 0
    assert calc_backup_minutes(4.86, 1000) == 248


def test_api_end_to_end():
    with TestClient(app) as client:
        # Overview
        ov = client.get("/api/overview")
        assert ov.status_code == 200
        ov_data = ov.json()
        assert ov_data["kpis"]["total_connected_devices"] == 54
        assert ov_data["kpis"]["data_quality_clean_rows"] == 5650471

        # Devices
        devs = client.get("/api/devices?system_type=solar_hybrid").json()
        assert devs["total"] == 25

        # Battery IQ (SV-0004 replacement trap check)
        bat = client.get("/api/battery/SV-0004").json()
        assert bat["metrics"]["battery_replaced_mid_year"] is True
        assert bat["metrics"]["detected_replacement_date"] == "2026-01-24"
        faults = client.get("/api/battery/SV-0004/faults").json()
        assert faults["summary"]["E04_full_year"] == 3925
        assert faults["summary"]["E04_current_battery"] == 0

        # Service Center workflow + persistence
        pri = client.get("/api/service/priorities").json()
        assert pri["total"] == 54
        first_case_id = pri["cases"][0]["case_id"]
        patch = client.patch(
            f"/api/service/cases/{first_case_id}",
            json={"status": "Contacted", "assigned_technician": "Rohan", "note": "Called customer"},
        )
        assert patch.status_code == 200
        assert patch.json()["case"]["status"] == "Contacted"
        assert patch.json()["case"]["assigned_technician"] == "Rohan"
        assert len(patch.json()["case"]["notes"]) >= 1

        # Energy Intelligence
        en = client.get("/api/energy/SV-0002").json()
        assert len(en["hourly_profile"]) == 24
        comp = client.post(
            "/api/energy/SV-0002/complaint",
            json={"complaint": "Solar panels work but the electricity bill barely changes."},
        )
        assert comp.status_code == 200
        assert "missing_information" in comp.json()

        # Market Intelligence
        mkt = client.get("/api/market/rankings").json()
        assert len(mkt["rankings"]) == 12
        assert mkt["rankings"][0]["area"] == "Peenya Industrial Area"

        # Smart Buying Advisor + PDF export + No-purchase win
        ev_wf = client.post(
            "/api/advisor/evaluate",
            json={
                "area": "Whitefield",
                "monthly_bill_inr": 4500,
                "avg_load_w": 600,
                "peak_load_w": 1800,
                "budget_inr": 300000,
                "roof_available": True,
                "roof_kwp": 4.0,
                "subsidy_eligible": True,
            },
        )
        assert ev_wf.status_code == 200
        wf_data = ev_wf.json()
        assert wf_data["scenario_id"] is not None
        assert "HELIOS-3750" in wf_data["recommendation"]["recommended_option"]

        pdf = client.get(f"/api/advisor/report/{wf_data['scenario_id']}/pdf")
        assert pdf.status_code == 200
        assert pdf.content[:4] == b"%PDF"

        ev_jay = client.post(
            "/api/advisor/evaluate",
            json={
                "area": "Jayanagar",
                "monthly_bill_inr": 1600,
                "avg_load_w": 250,
                "peak_load_w": 500,
                "budget_inr": 50000,
                "roof_available": False,
                "roof_kwp": 0,
                "backup_minutes_today": 30,
            },
        )
        assert ev_jay.status_code == 200
        assert ev_jay.json()["recommendation"]["buy_nothing_better"] is True

        demos = client.get("/api/advisor/demonstrations").json()
        assert len(demos["demonstrations"]) == 3


def test_all_devices_complaints_no_nan_and_no_500():
    complaints = [
        "Inverter trips when a second AC is switched on.",
        "Backup ends before electricity returns.",
        "Solar panels work but the electricity bill barely changes.",
        "Battery becomes full early and solar energy appears underutilised.",
        "Customer wants to know whether adding more capacity is beneficial.",
    ]
    with TestClient(app) as client:
        devs = client.get("/api/devices").json()["devices"]
        assert len(devs) == 54
        # Representative units covering home_ups, solar_hybrid, and grid_tie_solar
        for did in ["SV-0001", "SV-0002", "SV-0003", "SV-0004", "SV-0010", "SV-0011", "SV-0035", "SV-0044"]:
            bat = client.get(f"/api/battery/{did}")
            assert bat.status_code == 200
            for c in complaints:
                resp = client.post(f"/api/energy/{did}/complaint", json={"complaint": c})
                assert resp.status_code == 200
                payload_str = str(resp.json()).lower()
                assert " nan " not in payload_str
                assert "nan%" not in payload_str
                assert "nan kwh" not in payload_str
                assert "nan months" not in payload_str


def test_advisor_edge_cases():
    with TestClient(app) as client:
        # Zero bill, zero load, no roof
        r1 = client.post(
            "/api/advisor/evaluate",
            json={
                "area": "Whitefield",
                "monthly_bill_inr": 0,
                "budget_inr": 0,
                "roof_available": False,
                "roof_kwp": 0,
                "avg_load_w": 0,
                "peak_load_w": 0,
                "save_scenario": False,
            },
        )
        assert r1.status_code == 200
        assert r1.json()["recommendation"]["buy_nothing_better"] is True

        # Huge peak load > largest catalogue inverter + tiny budget
        r2 = client.post(
            "/api/advisor/evaluate",
            json={
                "area": "Peenya Industrial Area",
                "monthly_bill_inr": 15000,
                "budget_inr": 1000,
                "roof_available": True,
                "roof_kwp": 10,
                "avg_load_w": 5000,
                "peak_load_w": 9500,
                "save_scenario": False,
            },
        )
        assert r2.status_code == 200
        assert len(r2.json()["options"]) >= 3
