"""Smart Buying Advisor (Module 6): Load engineering, solar sizing, 5-option TCO, 3 real demos, and PDF report."""

from __future__ import annotations

from io import BytesIO
from typing import Any
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

FLEET_SOLAR_BENCHMARK = 4.098
SOLAR_KIT_PRICE_PER_KWP = 42000
INVERTER_EFFICIENCY = 0.85
POWER_FACTOR = 0.80
LEAD_ACID_LIFE_YRS = 3.5
LFP_LIFE_YRS = 8.0


def calc_subsidy_inr(pv_kwp: float, eligible: bool = True) -> int:
    if not eligible or pv_kwp <= 0:
        return 0
    first2 = min(pv_kwp, 2.0) * 30000
    third = max(0.0, min(pv_kwp, 3.0) - 2.0) * 18000
    return int(round(min(78000, first2 + third)))


def calc_backup_minutes(usable_kwh: float, avg_load_w: float) -> int:
    if usable_kwh <= 0 or avg_load_w <= 0:
        return 0
    return int(round((usable_kwh * INVERTER_EFFICIENCY / (avg_load_w / 1000.0)) * 60.0))


def replay_dark_hours(histogram: dict[str, float], backup_minutes: int) -> float:
    dark = 0.0
    for dur_str, freq in histogram.items():
        dur = float(dur_str)
        if dur > backup_minutes:
            dark += float(freq) * (dur - backup_minutes) / 60.0
    return round(dark, 1)


def _pick_smallest_inverter(inv_rows: list[dict], peak_w: float) -> tuple[dict, bool]:
    sorted_rows = sorted(inv_rows, key=lambda r: float(r["price_inr"]))
    for r in sorted_rows:
        if float(r["rated_w"]) * 0.9 >= peak_w:
            return r, False
    largest = max(inv_rows, key=lambda r: float(r["rated_w"]))
    return largest, True


def evaluate_advisor(
    payload: dict[str, Any],
    catalogue_df: pd.DataFrame,
    areas_by_name: dict[str, dict],
) -> dict[str, Any]:
    """Run full Step 1-6 Smart Buying Advisor evaluation."""
    area_name = payload.get("area", "Whitefield")
    area_obj = areas_by_name.get(area_name) or next(iter(areas_by_name.values()))
    hist = area_obj["histogram_min_per_unit_yr"]

    tariff = float(payload.get("tariff_inr_per_kwh") or 6.15)
    bill_inr = max(0.0, float(payload.get("monthly_bill_inr") or 0.0))
    monthly_kwh = float(payload["monthly_kwh"]) if payload.get("monthly_kwh") else (bill_inr / tariff if tariff > 0 else 0.0)
    annual_kwh = monthly_kwh * 12.0
    budget = float(payload.get("budget_inr") or 0.0)
    roof_avail = bool(payload.get("roof_available", True))
    roof_kwp = max(0.0, float(payload.get("roof_kwp") or 0.0)) if roof_avail else 0.0
    desired_backup_hrs = max(0.5, float(payload.get("desired_backup_hours") or 2.0))
    subsidy_eligible = bool(payload.get("subsidy_eligible", True))

    existing_inv_w = max(0.0, float(payload.get("existing_inverter_w") or 0.0))
    existing_bat_kwh = max(0.0, float(payload.get("existing_battery_kwh") or 0.0))
    existing_solar_kwp = max(0.0, float(payload.get("existing_solar_kwp") or 0.0))

    # Step 2: Load calculation from appliances or direct inputs
    appliances = payload.get("appliances") or []
    if appliances:
        connected_w = sum(float(a.get("watts", 0)) * int(a.get("qty", 1)) for a in appliances)
        critical_w = sum(float(a.get("watts", 0)) * int(a.get("qty", 1)) for a in appliances if a.get("critical", True))
        surge_w = sum(
            float(a.get("watts", 0)) * int(a.get("qty", 1)) * float(a.get("surge_factor", 1.0))
            for a in appliances
            if a.get("critical", True)
        )
        avg_load_w = max(50.0, critical_w if critical_w > 0 else connected_w * 0.6)
        peak_load_w = max(avg_load_w, surge_w if surge_w > 0 else connected_w * 0.85)
    else:
        raw_avg = payload.get("avg_load_w")
        raw_peak = payload.get("peak_load_w")
        avg_load_w = max(0.0, float(raw_avg)) if raw_avg is not None else 500.0
        peak_load_w = max(avg_load_w, float(raw_peak) if raw_peak is not None else avg_load_w * 1.5)
        connected_w = peak_load_w
        critical_w = avg_load_w
        surge_w = peak_load_w

    req_inverter_va = int(round((peak_load_w / POWER_FACTOR) / 50.0) * 50)
    req_bat_kwh_lfp = round((avg_load_w / 1000.0) * desired_backup_hrs / (INVERTER_EFFICIENCY * 0.90), 2)
    existing_backup_min = calc_backup_minutes(existing_bat_kwh, avg_load_w) if (existing_bat_kwh > 0 and avg_load_w > 0) else int(payload.get("backup_minutes_today") or 0)

    load_calc = {
        "connected_load_w": round(connected_w, 1),
        "critical_load_w": round(critical_w, 1),
        "simultaneous_demand_w": round(avg_load_w, 1),
        "surge_adjusted_peak_w": round(peak_load_w, 1),
        "required_inverter_va": req_inverter_va,
        "required_battery_kwh_lfp": req_bat_kwh_lfp,
        "existing_backup_minutes": existing_backup_min,
        "provenance": "Calculated (0.85 efficiency, 0.80 PF, 90% LFP DoD)" + (" from appliance estimates" if appliances else " from load inputs"),
    }

    # Step 3: Solar potential
    bill_sized_gt_kwp = annual_kwh / (FLEET_SOLAR_BENCHMARK * 365.0 * 0.80) if annual_kwh > 0 else 0.0
    rec_kwp = round(min(roof_kwp, max(1.0, bill_sized_gt_kwp), 6.0) * 2.0) / 2.0 if (roof_kwp >= 0.5 and bill_inr > 0) else 0.0
    est_gen_kwh_yr = round(rec_kwp * FLEET_SOLAR_BENCHMARK * 365.0, 1)
    est_self_kwh_yr = round(min(annual_kwh, est_gen_kwh_yr * 0.80), 1)
    est_export_kwh_yr = round(max(0.0, est_gen_kwh_yr - est_self_kwh_yr), 1)
    solar_analysis = {
        "recommended_kwp": rec_kwp,
        "benchmark_yield_kwh_per_kwp_day": FLEET_SOLAR_BENCHMARK,
        "annual_generation_kwh": est_gen_kwh_yr,
        "estimated_self_consumption_kwh": est_self_kwh_yr,
        "estimated_export_kwh": est_export_kwh_yr,
        "estimated_monthly_savings_gt_inr": int(round(est_self_kwh_yr * tariff / 12.0)),
        "provenance": {
            "benchmark_yield": "Measured (4 grid-tie units)",
            "bill_and_roof": "User assumption",
            "tariff_and_subsidy": "External reference (₹6.15/unit; PM Surya Ghar)",
        },
    }

    # Step 4-5: Product matching & Option comparison
    cat_records = catalogue_df.to_dict(orient="records")
    home_ups_list = [r for r in cat_records if r["category"] == "home_ups"]
    hyb_list = [r for r in cat_records if r["category"] == "solar_hybrid"]
    gt_list = [r for r in cat_records if r["category"] == "grid_tie_solar"]
    la_bats = [r for r in cat_records if r["sku"].startswith("BAT-TUB-")]
    lfp_bats = [r for r in cat_records if r["sku"].startswith("BAT-LFP-")]

    total_outage_hrs = replay_dark_hours(hist, 0)
    dark_target_hrs = total_outage_hrs if area_obj["tier"] == 3 else max(10.0, round(total_outage_hrs * 0.25, 1))
    base_annual_bill = bill_inr * 12.0

    options = []

    def make_option(
        code: str,
        label: str,
        title: str,
        skus: list[str],
        equip_inr: float,
        install_inr: float,
        subsidy_inr: float,
        annual_save_inr: float,
        maint_yr_inr: float,
        repl_5yr_inr: float,
        backup_min: int,
        peak_trip: bool,
        chemistry: str,
        notes: str,
    ) -> dict:
        initial = int(round(equip_inr + install_inr - subsidy_inr))
        net_ann_save = annual_save_inr - maint_yr_inr
        mo_net_save = int(round(net_ann_save / 12.0))
        payback = int(round(initial / mo_net_save)) if (initial > 0 and mo_net_save > 0) else None
        dark_hrs = replay_dark_hours(hist, backup_min)
        three_yr = int(round(initial + (base_annual_bill - net_ann_save) * 3.0))
        five_yr = int(round(initial + repl_5yr_inr + (base_annual_bill - net_ann_save) * 5.0))
        five_yr_baseline = int(round(base_annual_bill * 5.0))
        flags = []
        if budget > 0 and initial > budget:
            flags.append("Over budget")
        if peak_trip:
            flags.append("Peak load may trip inverter")
        if area_obj["tier"] == 3 and code in ("C", "D") and chemistry == "lfp" and total_outage_hrs < 30:
            flags.append("Outages here are short; large backup is more than needed")
        if code == "D_GT":
            flags.append("No backup during power cuts")
        return {
            "option_code": code,
            "option_group": label,
            "title": title,
            "skus": skus,
            "equipment_cost_inr": int(round(equip_inr)),
            "installation_cost_inr": int(round(install_inr)),
            "subsidy_inr": int(round(subsidy_inr)),
            "initial_investment_inr": initial,
            "monthly_savings_inr": int(round(annual_save_inr / 12.0)),
            "annual_savings_inr": int(round(annual_save_inr)),
            "maintenance_cost_yr_inr": int(round(maint_yr_inr)),
            "monthly_net_savings_inr": mo_net_save,
            "payback_months": payback,
            "three_year_cost_inr": three_yr,
            "five_year_cost_inr": five_yr,
            "net_5yr_financial_benefit_inr": five_yr_baseline - five_yr,
            "backup_minutes": backup_min,
            "dark_hours_yr": dark_hrs,
            "cuts_dark_enough": dark_hrs <= dark_target_hrs,
            "peak_may_trip": peak_trip,
            "flags": flags,
            "notes": notes,
        }

    # Option E (or Option A when keeping existing system): Keep existing / Buy nothing
    keep_code = "A" if (existing_inv_w > 0 or existing_bat_kwh > 0 or existing_solar_kwp > 0) else "E"
    keep_title = "Keep existing system (Buy nothing)" if keep_code == "A" else "Buy nothing"
    options.append(
        make_option(
            keep_code,
            "Option A — Keep existing" if keep_code == "A" else "Option E — Buy nothing new",
            keep_title,
            [],
            0,
            0,
            0,
            0,
            0,
            0,
            existing_backup_min,
            existing_inv_w > 0 and existing_inv_w * 0.9 < peak_load_w,
            "none",
            f"Retains existing setup ({existing_backup_min} min backup); ₹0 initial investment.",
        )
    )

    # Option B — Upgrade existing system (only if existing inverter >= peak*0.9 and roof available or battery needs upgrade)
    if existing_inv_w > 0 and existing_inv_w * 0.9 >= peak_load_w and existing_bat_kwh < req_bat_kwh_lfp:
        # Upgrade battery to 24V/12V LFP + health plan
        bat_opt = next((b for b in lfp_bats if float(b["usable_kwh"]) >= 2.4), lfp_bats[0])
        b_min = calc_backup_minutes(float(bat_opt["usable_kwh"]), avg_load_w)
        options.append(
            make_option(
                "B",
                "Option B — Upgrade existing system",
                f"Add LFP Battery ({bat_opt['sku']}) + Config Audit",
                [bat_opt["sku"], "SVC-CONFIG"],
                float(bat_opt["price_inr"]),
                600,
                0,
                0,
                0,
                0,
                b_min,
                False,
                "lfp",
                "Keeps working inverter and upgrades battery bank to LFP.",
            )
        )

    # Option C — Install suitable new Inverter + Battery (LFP & Lead-Acid)
    ups_inv, ups_trip = _pick_smallest_inverter(home_ups_list, peak_load_w)
    v_sys = int(ups_inv["system_voltage_v"])
    mult = v_sys // 12
    # Lead-acid bank
    chosen_la = max(la_bats, key=lambda b: float(b["usable_kwh"]))
    for b in sorted(la_bats, key=lambda x: float(x["price_inr"])):
        if replay_dark_hours(hist, calc_backup_minutes(float(b["usable_kwh"]) * mult, avg_load_w)) <= dark_target_hrs:
            chosen_la = b
            break
    la_kwh = float(chosen_la["usable_kwh"]) * mult
    la_price = float(chosen_la["price_inr"]) * mult
    options.append(
        make_option(
            "C_LA",
            "Option C — New Inverter + Lead-Acid",
            f"{ups_inv['sku']} + {mult}x {chosen_la['sku']}",
            [ups_inv["sku"], f"{mult}x {chosen_la['sku']}"],
            float(ups_inv["price_inr"]) + la_price,
            1500,
            0,
            0,
            600,  # distilled water / checkups
            la_price,
            calc_backup_minutes(la_kwh, avg_load_w),
            ups_trip,
            "lead_acid",
            f"{la_kwh:.2f} kWh usable lead-acid; includes 1 battery replacement at 3.5 years.",
        )
    )

    # LFP option
    v_lfps = sorted([b for b in lfp_bats if int(b["system_voltage_v"]) == v_sys], key=lambda x: float(x["price_inr"]))
    chosen_lfp = v_lfps[-1]
    for b in v_lfps:
        if replay_dark_hours(hist, calc_backup_minutes(float(b["usable_kwh"]), avg_load_w)) <= dark_target_hrs:
            chosen_lfp = b
            break
    options.append(
        make_option(
            "C",
            "Option C — New Inverter + LFP",
            f"{ups_inv['sku']} + {chosen_lfp['sku']}",
            [ups_inv["sku"], chosen_lfp["sku"]],
            float(ups_inv["price_inr"]) + float(chosen_lfp["price_inr"]),
            1500,
            0,
            0,
            0,
            0,
            calc_backup_minutes(float(chosen_lfp["usable_kwh"]), avg_load_w),
            ups_trip,
            "lfp",
            f"{float(chosen_lfp['usable_kwh']):.2f} kWh LFP (8-year life; zero 5-year replacement).",
        )
    )

    # Option D — Solar / Hybrid solutions (when roof >= 0.5 kWp & bill > 0)
    if roof_kwp >= 1.0 and bill_inr > 0:
        gt_kwp = max(1.0, round(min(roof_kwp, bill_sized_gt_kwp, 6.0) * 2.0) / 2.0)
        gt_inv = gt_list[0] if gt_kwp <= 3.6 else gt_list[1]
        gt_saved_kwh = min(annual_kwh, gt_kwp * FLEET_SOLAR_BENCHMARK * 365.0 * 0.80)
        options.append(
            make_option(
                "D_GT",
                "Option D — Grid-Tie Solar",
                f"{gt_inv['sku']} + {gt_kwp} kWp Panels",
                [gt_inv["sku"], f"{gt_kwp}x PV-KIT-1KW"],
                float(gt_inv["price_inr"]) + gt_kwp * SOLAR_KIT_PRICE_PER_KWP,
                0,  # PV-KIT-1KW includes installation
                calc_subsidy_inr(gt_kwp, subsidy_eligible),
                gt_saved_kwh * tariff,
                1800,  # SVC-AMC
                0,
                0,
                False,
                "none",
                "Lowest cost solar bill-saver; gives zero backup during power cuts.",
            )
        )

    if roof_kwp >= 0.5 and bill_inr > 0:
        bill_hyb_kwp = annual_kwh / (FLEET_SOLAR_BENCHMARK * 365.0 * 0.95)
        desired_kwp = min(roof_kwp, bill_hyb_kwp)
        hyb_inv, hyb_trip = _pick_smallest_inverter(hyb_list, peak_load_w)
        if desired_kwp > float(hyb_inv["max_pv_wp"]) / 1000.0:
            bigger = [
                r for r in sorted(hyb_list, key=lambda x: float(x["price_inr"]))
                if float(r["rated_w"]) * 0.9 >= peak_load_w and float(r["max_pv_wp"]) / 1000.0 >= min(roof_kwp, desired_kwp)
            ]
            if bigger:
                hyb_inv, hyb_trip = bigger[0], False
        hyb_kwp = max(0.5, round(min(roof_kwp, float(hyb_inv["max_pv_wp"]) / 1000.0, desired_kwp) * 2.0) / 2.0)
        hv = int(hyb_inv["system_voltage_v"])
        h_lfps = sorted([b for b in lfp_bats if int(b["system_voltage_v"]) == hv], key=lambda x: float(x["price_inr"]))
        if hv == 48 and hyb_kwp >= 2.5:
            h_lfps = [b for b in h_lfps if float(b["usable_kwh"]) >= 4.0] or h_lfps
        chosen_hbat = h_lfps[-1]
        for b in h_lfps:
            if replay_dark_hours(hist, calc_backup_minutes(float(b["usable_kwh"]), avg_load_w)) <= dark_target_hrs:
                chosen_hbat = b
                break
        hyb_saved_kwh = min(annual_kwh, hyb_kwp * FLEET_SOLAR_BENCHMARK * 365.0 * 0.95)
        options.append(
            make_option(
                "D",
                "Option D — Solar Hybrid",
                f"{hyb_inv['sku']} + {chosen_hbat['sku']} + {hyb_kwp} kWp Panels",
                [hyb_inv["sku"], chosen_hbat["sku"], f"{hyb_kwp}x PV-KIT-1KW"],
                float(hyb_inv["price_inr"]) + float(chosen_hbat["price_inr"]) + hyb_kwp * SOLAR_KIT_PRICE_PER_KWP,
                0,
                calc_subsidy_inr(hyb_kwp, subsidy_eligible),
                hyb_saved_kwh * tariff,
                2400,  # SVC-HEALTH-PLAN
                0,
                calc_backup_minutes(float(chosen_hbat["usable_kwh"]), avg_load_w),
                hyb_trip,
                "lfp",
                "Full solar generation + LFP backup during outages.",
            )
        )

    # Step 6: Pick Best Technical, Best Budget, Best 5-yr Financial, Overall Winner
    tech_pass = [o for o in options if o["cuts_dark_enough"] and not o["peak_may_trip"]]
    in_budget = [o for o in (tech_pass or options) if budget <= 0 or o["initial_investment_inr"] <= budget]

    best_tech = min(tech_pass, key=lambda o: o["dark_hours_yr"]) if tech_pass else min(options, key=lambda o: o["dark_hours_yr"])
    best_budget = min(in_budget, key=lambda o: o["initial_investment_inr"]) if in_budget else min(options, key=lambda o: o["initial_investment_inr"])
    best_fin = min(options, key=lambda o: o["five_year_cost_inr"])

    if avg_load_w == 0 and peak_load_w == 0 and bill_inr == 0:
        recommended = options[0]
    else:
        pool = [o for o in tech_pass if (budget <= 0 or o["initial_investment_inr"] <= budget)] or tech_pass or options
        recommended = min(pool, key=lambda o: o["five_year_cost_inr"])
    recommended["is_recommended"] = True

    avoid = [o["title"] for o in options if o["flags"] and o is not recommended]
    buy_nothing_better = recommended["option_code"] in ("A", "E")

    why_rec = (
        f"In {area_name} ({total_outage_hrs:.1f} outage hrs/yr), {recommended['title']} delivers the lowest 5-year total cost "
        f"(₹{recommended['five_year_cost_inr']:,}) while keeping dark hours at {recommended['dark_hours_yr']:.1f} hrs/yr"
        + (f" within your ₹{int(budget):,} budget." if budget > 0 else ".")
    )

    return {
        "area_summary": {
            "area": area_name,
            "tier": area_obj["tier"],
            "outage_hours_per_unit_yr": total_outage_hrs,
            "dark_target_hours_yr": dark_target_hrs,
        },
        "load_calculation": load_calc,
        "solar_analysis": solar_analysis,
        "options": options,
        "recommendation": {
            "recommended_option": recommended["title"],
            "recommended_code": recommended["option_code"],
            "best_technical_fit": best_tech["title"],
            "best_budget_fit": best_budget["title"],
            "best_long_term_financial_fit": best_fin["title"],
            "why_recommended": why_rec,
            "what_to_avoid": avoid or ["None — all evaluated options are viable."],
            "buy_nothing_better": buy_nothing_better,
        },
    }


def build_three_demonstrations(
    features_df: pd.DataFrame,
    catalogue_df: pd.DataFrame,
    areas_by_name: dict[str, dict],
) -> list[dict]:
    """Build 3 real household demonstrations strictly separating measured telemetry vs hypothetical inputs."""
    demos = [
        {
            "device_id": "SV-0011",
            "case_title": "1. Load & Capacity Investigation (Overworked Silent Home UPS)",
            "hypothetical_inputs": {
                "area": "Whitefield",
                "monthly_bill_inr": 4500,
                "budget_inr": 280000,
                "roof_available": True,
                "roof_kwp": 4.0,
                "avg_load_w": 320,
                "peak_load_w": 1600,
                "desired_backup_hours": 3.0,
                "existing_inverter_w": 800,
                "existing_battery_kwh": 0.96,
                "subsidy_eligible": True,
            },
            "assumption_impact": "Monthly bill (₹4,500), budget (₹2.8L), and 4 kWp roof space are hypothetical because utility bills and roof surveys are not in the telemetry export. Changing roof_available to False shifts the winner from Solar Hybrid to Home UPS + LFP.",
        },
        {
            "device_id": "SV-0004",
            "case_title": "2. Battery Inspection Before Buying (Replaced 50 Ah Hybrid Still Cycling 81.5%)",
            "hypothetical_inputs": {
                "area": "Sarjapur Road",
                "monthly_bill_inr": 3500,
                "budget_inr": 120000,
                "roof_available": True,
                "roof_kwp": 4.0,
                "avg_load_w": 564,
                "peak_load_w": 1200,
                "desired_backup_hours": 4.0,
                "existing_inverter_w": 3000,
                "existing_battery_kwh": 2.43,
                "existing_solar_kwp": 4.0,
                "subsidy_eligible": True,
            },
            "assumption_impact": "Sarjapur Road only sees 14.3 outage hrs/yr, yet SV-0004 cycles 81.5% DoD daily because its 50 Ah battery fills by 11 AM and drains overnight. Telemetry proves it needs a battery-bank inspection/step-up rather than buying a whole new inverter.",
        },
        {
            "device_id": "SV-0035",
            "case_title": "3. Retain Existing Setup ('Buy Nothing' Wins)",
            "hypothetical_inputs": {
                "area": "BTM Layout",
                "monthly_bill_inr": 2200,
                "budget_inr": 80000,
                "roof_available": True,
                "roof_kwp": 3.0,
                "avg_load_w": 250,
                "peak_load_w": 600,
                "desired_backup_hours": 3.0,
                "existing_inverter_w": 3000,
                "existing_battery_kwh": 9.72,
                "existing_solar_kwp": 3.0,
                "subsidy_eligible": True,
            },
            "assumption_impact": "SV-0035 already covers 91.7% of its measured home load from solar with 97.5% SOH and 0 post-replacement faults. Even under varying hypothetical bill assumptions, keeping the existing setup beats buying new hardware.",
        },
    ]

    out = []
    for d in demos:
        f_row = features_df[features_df["device_id"] == d["device_id"]].iloc[0]
        eval_res = evaluate_advisor(d["hypothetical_inputs"], catalogue_df, areas_by_name)
        out.append({
            "device_id": d["device_id"],
            "case_title": d["case_title"],
            "measured_telemetry": {
                "system_type": f_row["system_type"],
                "sku": f_row["sku"],
                "area": f_row["area"],
                "outage_hours": float(f_row["outage_hours"]),
                "mean_load_w": None if pd.isna(f_row["mean_load_w"]) else float(f_row["mean_load_w"]),
                "p95_load_w": None if pd.isna(f_row["p95_load_w"]) else float(f_row["p95_load_w"]),
                "daily_dod_pct": None if pd.isna(f_row["daily_dod_pct"]) else float(f_row["daily_dod_pct"]),
                "latest_soh_pct": None if pd.isna(f_row["latest_soh_pct"]) else float(f_row["latest_soh_pct"]),
                "solar_yield_kwh_per_kwp_day": None if pd.isna(f_row["solar_yield_kwh_per_kwp_day"]) else float(f_row["solar_yield_kwh_per_kwp_day"]),
                "bill_and_roof_in_dataset": "Not available in telemetry export",
            },
            "hypothetical_inputs": d["hypothetical_inputs"],
            "assumption_impact": d["assumption_impact"],
            "evaluation": eval_res,
        })
    return out


def generate_scenario_pdf(eval_result: dict[str, Any]) -> bytes:
    """Render a clean, printable customer-facing buying comparison PDF."""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("SURYA INTELLIGENCE — Customer Energy Recommendation Report", styles["Title"]))
    story.append(Paragraph("From Data to Decisions. Smarter Energy for a Brighter Tomorrow.", styles["Normal"]))
    story.append(Spacer(1, 10))

    rec = eval_result["recommendation"]
    area_s = eval_result["area_summary"]
    story.append(Paragraph(f"<b>Area:</b> {area_s['area']} (Tier {area_s['tier']} · {area_s['outage_hours_per_unit_yr']} outage hrs/yr)", styles["Normal"]))
    story.append(Paragraph(f"<b>Recommended Option:</b> {rec['recommended_option']}", styles["Heading2"]))
    story.append(Paragraph(rec["why_recommended"].replace("₹", "Rs "), styles["Normal"]))
    story.append(Spacer(1, 10))

    rows = [["Option", "You Pay (INR)", "Monthly Save", "Payback", "Dark hrs/yr", "5-Yr Cost (INR)"]]
    for o in eval_result["options"]:
        pb = f"{o['payback_months']} mo" if o["payback_months"] else "N/A"
        rows.append([
            o["title"],
            f"Rs {o['initial_investment_inr']:,}",
            f"Rs {o['monthly_savings_inr']:,}",
            pb,
            f"{o['dark_hours_yr']:.1f}",
            f"Rs {o['five_year_cost_inr']:,}",
        ])
    t = Table(rows, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14213D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5EAF1")),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
    ]))
    story.append(t)
    story.append(Spacer(1, 12))
    story.append(Paragraph("<i>Prototype note: Estimates use Rs 6.15/unit tariff and PM Surya Ghar panel subsidy rules; re-verify local BESCOM tariff slabs and site roof conditions before final quotation.</i>", styles["Normal"]))
    doc.build(story)
    return buf.getvalue()
