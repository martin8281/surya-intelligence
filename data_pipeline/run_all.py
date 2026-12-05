"""End-to-end Phase 3 data pipeline runner."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

from data_pipeline.ingestion import list_telemetry_csvs, load_catalogue, load_devices, resolve_raw_dir
from data_pipeline.gateway_normalization import normalize_fw1_frame, normalize_fw2_frame
from data_pipeline.validation import (
    deduplicate_timestamps,
    detect_battery_replacements,
    detect_telemetry_gaps,
    validate_frame,
)
from data_pipeline.feature_engineering import compute_device_features
from data_pipeline.aggregation import (
    build_area_analytics,
    build_daily_device_metrics,
    build_monthly_fleet_metrics,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "data" / "reports"


def run_pipeline() -> dict:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_dir = resolve_raw_dir()
    devices = load_devices(raw_dir)
    catalogue = load_catalogue(raw_dir)
    fw_map = dict(zip(devices["device_id"], devices["gateway_fw"]))

    counts = {
        "raw_files": 0,
        "raw_rows_total": 0,
        "fw1_raw_rows": 0,
        "fw2_raw_rows": 0,
        "clock_reset_rows_dropped": 0,
        "exact_duplicates_dropped": 0,
        "timestamp_overlap_duplicates_dropped": 0,
        "soc_over_100_blanked": 0,
        "sentinel_temp_blanked": 0,
        "undocumented_fw1_fault_codes": {},
    }

    frames = []
    for path in list_telemetry_csvs(raw_dir):
        did = path.stem
        counts["raw_files"] += 1
        raw_df = pd.read_csv(path, low_memory=False)
        counts["raw_rows_total"] += len(raw_df)

        if str(fw_map[did]).startswith("1."):
            counts["fw1_raw_rows"] += len(raw_df)
            norm_df, norm_meta = normalize_fw1_frame(raw_df)
        else:
            counts["fw2_raw_rows"] += len(raw_df)
            norm_df, norm_meta = normalize_fw2_frame(raw_df)

        val_df, val_meta = validate_frame(norm_df)
        counts["sentinel_temp_blanked"] += norm_meta["sentinel_temp_blanked"]
        counts["clock_reset_rows_dropped"] += val_meta["clock_reset_rows_dropped"]
        counts["exact_duplicates_dropped"] += val_meta["exact_duplicates_dropped"]
        counts["soc_over_100_blanked"] += val_meta["soc_over_100_blanked"]
        for k, v in norm_meta["undocumented_fault_codes"].items():
            counts["undocumented_fw1_fault_codes"][k] = counts["undocumented_fw1_fault_codes"].get(k, 0) + v

        frames.append(val_df)

    combined, overlap_meta = deduplicate_timestamps(pd.concat(frames, ignore_index=True))
    counts["timestamp_overlap_duplicates_dropped"] = overlap_meta["timestamp_overlap_duplicates_dropped"]
    counts["total_duplicates_dropped"] = counts["exact_duplicates_dropped"] + counts["timestamp_overlap_duplicates_dropped"]
    counts["clean_rows_total"] = int(len(combined))
    counts["clean_units"] = int(combined["device_id"].nunique())

    for col in ["grid_power_w", "pv_power_w", "load_power_w", "cell_imbalance_mv", "cycle_count"]:
        combined[col] = combined[col].round().astype("Int64")
    for col in ["grid_voltage_v", "battery_voltage_v", "battery_current_a", "battery_soc_pct", "battery_soh_pct", "battery_temp_c"]:
        combined[col] = combined[col].astype("float64")

    devices_enriched, rep_events = detect_battery_replacements(combined, devices)
    gaps = detect_telemetry_gaps(
        combined, {r["device_id"]: r["replacement_date"] for r in rep_events}
    )
    features = compute_device_features(combined, devices_enriched)
    daily = build_daily_device_metrics(combined)
    monthly = build_monthly_fleet_metrics(daily, devices_enriched)
    areas = build_area_analytics(combined, devices_enriched, features)

    gts = features[features["system_type"] == "grid_tie_solar"]
    gt_benchmark = round(float(gts["solar_yield_kwh_per_kwp_day"].mean()), 3)

    # Save processed datasets
    combined.to_parquet(PROCESSED_DIR / "clean_telemetry.parquet", index=False)
    daily.to_parquet(PROCESSED_DIR / "device_daily_metrics.parquet", index=False)
    devices_enriched.to_csv(PROCESSED_DIR / "devices_cleaned.csv", index=False)
    catalogue.to_csv(PROCESSED_DIR / "catalogue.csv", index=False)
    features.to_csv(PROCESSED_DIR / "device_features.csv", index=False)
    monthly.to_csv(PROCESSED_DIR / "fleet_monthly_metrics.csv", index=False)

    with open(PROCESSED_DIR / "area_analytics.json", "w", encoding="utf-8") as f:
        json.dump({"gt_benchmark_kwh_per_kwp_day": gt_benchmark, "areas": areas}, f, indent=2)

    report = {
        "counts": counts,
        "battery_replacements": rep_events,
        "telemetry_gaps_gt30m": gaps,
        "gt_benchmark_kwh_per_kwp_day": gt_benchmark,
    }
    with open(REPORTS_DIR / "data_quality_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


if __name__ == "__main__":
    res = run_pipeline()
    print(json.dumps(res, indent=2))
