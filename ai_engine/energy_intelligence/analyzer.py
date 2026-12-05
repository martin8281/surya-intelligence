"""Energy Intelligence: device-aware energy flows, hourly profiles, and 5 complaint workflows."""

from __future__ import annotations

import numpy as np
import pandas as pd

WH_PER_W = (5.0 / 60.0) / 1000.0
FLEET_BENCHMARK_YIELD = 4.098

COMPLAINT_CATEGORIES = [
    "Inverter trips when a second AC is switched on.",
    "Backup ends before electricity returns.",
    "Solar panels work but the electricity bill barely changes.",
    "Battery becomes full early and solar energy appears underutilised.",
    "Customer wants to know whether adding more capacity is beneficial.",
]


def compute_energy_flows(device_row: pd.Series, dev_telemetry: pd.DataFrame) -> dict:
    """Compute energy flow paths strictly reflecting supported hardware architecture."""
    st = device_row["system_type"]
    obs_days = max(1.0, len(dev_telemetry) / 288.0)

    grid_s = dev_telemetry["grid_power_w"].dropna().astype(float)
    grid_import_kwh_day = round(float(grid_s.clip(lower=0).sum() * WH_PER_W / obs_days), 2)
    grid_export_kwh_day = round(float((-grid_s.clip(upper=0)).sum() * WH_PER_W / obs_days), 2)

    if st == "grid_tie_solar":
        pv_kwh_day = round(float(dev_telemetry["pv_power_w"].dropna().sum() * WH_PER_W / obs_days), 2)
        return {
            "system_type": st,
            "supported_paths": ["Solar -> Inverter -> Home & Grid (export)"],
            "daily_flows_kwh": {
                "solar_generated": pv_kwh_day,
                "grid_import": grid_import_kwh_day,
                "grid_export": grid_export_kwh_day,
                "home_backup_load": None,
                "battery_charge": None,
                "battery_discharge": None,
            },
            "note": "Grid-tie inverters have no battery or dedicated backup load circuit; house consumption is not measured at the inverter.",
        }

    load_kwh_day = round(float(dev_telemetry["load_power_w"].dropna().sum() * WH_PER_W / obs_days), 2)
    bat_p_w = dev_telemetry["battery_voltage_v"] * dev_telemetry["battery_current_a"]
    # battery_current_a > 0 = discharging, < 0 = charging
    bat_dis_kwh_day = round(float(bat_p_w.clip(lower=0).sum() * WH_PER_W / obs_days), 2)
    bat_chg_kwh_day = round(float((-bat_p_w.clip(upper=0)).sum() * WH_PER_W / obs_days), 2)

    if st == "home_ups":
        return {
            "system_type": st,
            "supported_paths": [
                "Grid -> Inverter -> Home Backup Load",
                "Grid -> Inverter -> Battery",
                "Battery -> Inverter -> Home Backup Load",
            ],
            "daily_flows_kwh": {
                "solar_generated": None,
                "grid_import": grid_import_kwh_day,
                "grid_export": 0.0,
                "home_backup_load": load_kwh_day,
                "battery_charge": bat_chg_kwh_day,
                "battery_discharge": bat_dis_kwh_day,
            },
            "note": "Home UPS has no solar input; solar paths are disabled.",
        }

    pv_kwh_day = round(float(dev_telemetry["pv_power_w"].dropna().sum() * WH_PER_W / obs_days), 2)
    return {
        "system_type": st,
        "supported_paths": [
            "Solar -> Inverter -> Home Load",
            "Solar -> Inverter -> Battery",
            "Grid -> Inverter -> Home Load",
            "Grid -> Inverter -> Battery",
            "Battery -> Inverter -> Home Load",
        ],
        "daily_flows_kwh": {
            "solar_generated": pv_kwh_day,
            "grid_import": grid_import_kwh_day,
            "grid_export": grid_export_kwh_day,
            "home_backup_load": load_kwh_day,
            "battery_charge": bat_chg_kwh_day,
            "battery_discharge": bat_dis_kwh_day,
        },
        "note": "Energy computed from timestamp-aware 5-minute intervals ((W * 5/60)/1000 kWh).",
    }


def compute_hourly_profile(dev_telemetry: pd.DataFrame) -> list[dict]:
    """Compute average 24-hour IST profile for load, PV, grid, and SOC."""
    g = dev_telemetry.copy()
    g["hour"] = g["timestamp"].dt.hour
    prof = []
    for hr in range(24):
        sub = g[g["hour"] == hr]
        prof.append({
            "hour_ist": hr,
            "label": f"{hr:02d}:00",
            "avg_grid_w": round(float(sub["grid_power_w"].mean()), 1) if sub["grid_power_w"].notna().any() else None,
            "avg_pv_w": round(float(sub["pv_power_w"].mean()), 1) if sub["pv_power_w"].notna().any() else None,
            "avg_load_w": round(float(sub["load_power_w"].mean()), 1) if sub["load_power_w"].notna().any() else None,
            "avg_soc_pct": round(float(sub["battery_soc_pct"].mean()), 1) if sub["battery_soc_pct"].notna().any() else None,
        })
    return prof


def investigate_complaint(device_row: pd.Series, dev_features: pd.Series, complaint: str) -> dict:
    """Return structured evidence-backed investigation for one of the 5 customer complaints."""
    rated_w = float(dev_features["rated_w"])
    p95_w = dev_features["p95_load_w"]
    max_w = int(dev_features["max_load_w"]) if pd.notna(dev_features["max_load_w"]) else None
    gt_rated = int(dev_features["readings_gt_rated_w"]) if pd.notna(dev_features["readings_gt_rated_w"]) else 0
    outage_hrs = float(dev_features["outage_hours"])
    e03 = int(dev_features["fault_E03"]) if pd.notna(dev_features["fault_E03"]) else None
    pv_kwp = float(dev_features["pv_capacity_wp"]) / 1000.0
    yld = dev_features["solar_yield_kwh_per_kwp_day"]
    avg_load_kwh = dev_features["avg_daily_load_kwh"]
    bat_age = dev_features["battery_age_months"]
    bat_age_str = f"{bat_age:.1f} months" if pd.notna(bat_age) else "Not applicable (no battery bank)"

    if "second AC" in complaint or "trips" in complaint:
        return {
            "complaint": complaint,
            "relevant_evidence": [
                (
                    f"Inverter continuous rating is {int(rated_w):,} W; observed 95th-percentile load is {p95_w:.0f} W and peak is {max_w:,} W."
                    if pd.notna(p95_w) and max_w is not None
                    else "Load telemetry not measured on grid-tie model."
                ),
                f"Load exceeded {int(rated_w):,} W in {gt_rated:,} readings; E01 overload alerts: {int(dev_features['fault_E01']) if pd.notna(dev_features['fault_E01']) else 'Not reported on this model'}.",
            ],
            "possible_explanation": "A typical 1.5-ton AC draws ~1,500–2,000 W running (plus compressor startup surge). Two ACs easily exceed single-phase backup inverter ratings.",
            "missing_information": "Exact appliance nameplate wattage on the backup sub-panel and whether ACs are wired to raw utility mains or inverter output.",
            "recommended_next_step": "Move heavy HVAC circuits onto non-backup mains or upgrade to a higher-wattage inverter / dedicated split circuit.",
            "provenance": "Measured telemetry + engineering rating rule",
        }
    if "Backup ends" in complaint:
        dod_val = dev_features["daily_dod_pct"]
        dod_str = f"{dod_val:.1f}%" if pd.notna(dod_val) else "N/A (no battery bank)"
        return {
            "complaint": complaint,
            "relevant_evidence": [
                f"Unit experienced {outage_hrs:.1f} outage hours over the year; daily DoD is {dod_str}.",
                f"Low-battery shutdown alerts (E03): {e03 if e03 is not None else 'Not reported on this model'}; battery age: {bat_age_str}.",
            ],
            "possible_explanation": "Either outage duration exceeds usable battery watt-hours at current house load, or an ageing/undersized battery is depleting early.",
            "missing_information": "Exact appliances kept ON during power cuts and lead-acid electrolyte / load-test state (for Home UPS).",
            "recommended_next_step": "Audit critical backup load watts, verify battery SOH/water level, and compare outage histogram against battery usable kWh.",
            "provenance": "Measured telemetry + outage duration check",
        }
    if "bill barely changes" in complaint:
        load_str = f"{avg_load_kwh:.2f} kWh/day" if pd.notna(avg_load_kwh) else "Not measured on grid-tie inverter"
        return {
            "complaint": complaint,
            "relevant_evidence": [
                f"Solar yield is {yld:.2f} kWh/kWp/day (fleet grid-tie benchmark: {FLEET_BENCHMARK_YIELD:.2f} kWh/kWp/day)." if pd.notna(yld) else "This unit has no solar panels.",
                f"Measured backup/inverter load: {load_str}; grid import averages {dev_features['avg_daily_grid_import_kwh']:.2f} kWh/day.",
            ],
            "possible_explanation": "Telemetry measures inverter-connected circuits only — unmonitored mains loads (ACs, geysers), BESCOM tariff slab jumps, or inverter utility_first settings can leave the total utility bill high even when panels produce.",
            "missing_information": "Actual BESCOM monthly utility bills, whole-home meter readings, and net-metering export credit status.",
            "recommended_next_step": "Collect 3 months of utility bills and verify inverter output_priority = solar_first before attributing bill issues to panel output.",
            "provenance": "Measured telemetry (explicitly noting missing utility-meter data)",
        }
    if "full early" in complaint or "underutilised" in complaint:
        return {
            "complaint": complaint,
            "relevant_evidence": [
                f"Battery reaches >=98% SOC before 11:00 IST on {dev_features['pct_full_by_11am']}% of days." if pd.notna(dev_features["pct_full_by_11am"]) else "Not a solar hybrid unit (no solar-to-battery charging path).",
                f"Solar yield is {yld:.2f} kWh/kWp/day vs {FLEET_BENCHMARK_YIELD:.2f} benchmark ({pv_kwp:g} kWp installed)." if pd.notna(yld) else "Solar PV telemetry is not supported on this Home UPS model (0 kWp installed).",
            ],
            "possible_explanation": "With no grid export and a small battery bank (e.g., 50 Ah), once the battery fills mid-morning and daytime home load is low, the MPPT curtails remaining rooftop generation.",
            "missing_information": "Whether daytime appliances (washing machine, water pump, EV/WFH loads) can be shifted to 11:00–15:00 IST or if net metering is enabled.",
            "recommended_next_step": "Shift heavy daytime chores to midday or step up battery bank capacity to capture afternoon generation.",
            "provenance": "Measured SOC + PV telemetry",
        }
    # 5. Adding more capacity
    yield_str = f"{yld:.2f} kWh/kWp/day" if pd.notna(yld) else "Not supported"
    return {
        "complaint": complaint,
        "relevant_evidence": [
            f"Current rated output: {int(rated_w):,} W (95th-percentile load: {p95_w:.0f} W); daily load: {avg_load_kwh:.2f} kWh/day." if pd.notna(p95_w) and pd.notna(avg_load_kwh) else f"Solar PV: {pv_kwp:g} kWp yielding {yield_str}.",
            f"Outages: {outage_hrs:.1f} hrs/yr; current battery age: {bat_age_str}.",
        ],
        "possible_explanation": "Capacity expansion only pays off if existing inverter is overloaded, battery cycles >70% DoD/curtails solar, or area outages exceed current backup minutes.",
        "missing_information": "Planned new appliances, roof expansion space, monthly utility bill, and customer budget.",
        "recommended_next_step": "Run the customer's parameters through the Smart Buying Advisor (Module 6) to test whether upgrading or keeping existing hardware yields lower 5-year cost.",
        "provenance": "Measured telemetry + capacity analysis",
    }
