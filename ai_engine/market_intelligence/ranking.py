"""Market Intelligence: transparent area opportunity scoring and product matching."""

from __future__ import annotations

import pandas as pd

FORMULA_WEIGHTS = {
    "outage_intensity": 0.40,
    "long_cut_severity": 0.25,
    "voltage_stress": 0.15,
    "fleet_upsell_signal": 0.20,
}


def compute_area_rankings(areas: list[dict], unit_assessments: list[dict]) -> list[dict]:
    """Rank the 12 Bengaluru areas using a documented 0-100 opportunity score."""
    if not areas:
        return []

    max_out = max(a["outage_hours_per_unit_yr"] for a in areas) or 1.0
    max_gt1h = max(a["outages_gt_1h_per_unit_yr"] for a in areas) or 1.0
    max_bo = max(a["brownout_hours_per_unit_yr"] for a in areas) or 1.0

    # Upsell/mismatch signal per area = share of connected units flagged for overload, small battery, or solar wasted
    upsell_tags = {"OVERLOADED_INVERTER", "BATTERY_TOO_SMALL", "SOLAR_WASTED", "BATTERY_OLD"}
    area_units: dict[str, list[dict]] = {}
    for u in unit_assessments:
        area_units.setdefault(u["area"], []).append(u)

    ranked = []
    for a in areas:
        name = a["area"]
        u_list = area_units.get(name, [])
        upsell_share = (
            sum(1 for u in u_list if any(t in upsell_tags for t in u["tags"])) / len(u_list)
            if u_list
            else 0.0
        )

        s_out = a["outage_hours_per_unit_yr"] / max_out
        s_gt1 = a["outages_gt_1h_per_unit_yr"] / max_gt1h
        s_volt = a["brownout_hours_per_unit_yr"] / max_bo
        score = 100.0 * (
            FORMULA_WEIGHTS["outage_intensity"] * s_out
            + FORMULA_WEIGHTS["long_cut_severity"] * s_gt1
            + FORMULA_WEIGHTS["voltage_stress"] * s_volt
            + FORMULA_WEIGHTS["fleet_upsell_signal"] * upsell_share
        )

        if a["tier"] == 1:
            rec_sku = "HELIOS-3750 + BAT-LFP-48-100"
            why = f"Tier 1 outage zone ({a['outage_hours_per_unit_yr']} hrs/yr, {a['outages_gt_1h_per_unit_yr']} cuts >1 hr/yr) with {a['brownout_hours_per_unit_yr']} brownout hrs/yr."
        elif a["tier"] == 2:
            rec_sku = "HELIOS-2750 + BAT-LFP-24-100"
            why = f"Tier 2 moderate outage zone ({a['outage_hours_per_unit_yr']} hrs/yr, {a['outages_gt_1h_per_unit_yr']} cuts >1 hr/yr) needing balanced backup + solar bill savings."
        else:
            rec_sku = "HELIOS-GT-3K / HELIOS-GT-5K"
            why = f"Tier 3 low outage zone ({a['outage_hours_per_unit_yr']} hrs/yr, median {a['median_outage_min']} min); focus on rooftop solar bill savings without overselling big LFP banks."

        ranked.append({
            **a,
            "upsell_mismatch_share": round(upsell_share * 100.0, 1),
            "opportunity_score": round(score, 1),
            "recommended_product": rec_sku,
            "why_suitable": why,
            "supporting_evidence": f"{a['n_units']} connected units; {a['outage_events_per_unit_yr']} cuts/yr; {a['e05_per_reporting_unit_yr']} E05 alerts/reporting unit/yr.",
            "limitations": f"Sample of {a['n_units']} connected units only; dealer sales volume and local market share data were not supplied.",
        })

    return sorted(ranked, key=lambda x: -x["opportunity_score"])
