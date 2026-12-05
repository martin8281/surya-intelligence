"""Daily, monthly, and area-level telemetry aggregations."""

from __future__ import annotations

import numpy as np
import pandas as pd

OUTAGE_V_THRESH = 50.0
WH_PER_W = (5.0 / 60.0) / 1000.0


def build_daily_device_metrics(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate 5-minute readings to daily per-device metrics for fast UI charts."""
    df = clean_df.copy()
    df["date"] = df["timestamp"].dt.strftime("%Y-%m-%d")
    df["is_outage"] = df["grid_voltage_v"] < OUTAGE_V_THRESH
    df["is_e01"] = df["fault_code"] == "E01"
    df["is_e03"] = df["fault_code"] == "E03"
    df["is_e04"] = df["fault_code"] == "E04"
    df["is_e05"] = df["fault_code"] == "E05"

    grouped = df.groupby(["device_id", "date"], as_index=False)
    daily = grouped.agg(
        readings=("timestamp", "count"),
        outage_minutes=("is_outage", lambda s: int(s.sum()) * 5),
        avg_load_w=("load_power_w", "mean"),
        p95_load_w=("load_power_w", lambda s: float(np.percentile(s.dropna(), 95)) if s.notna().any() else np.nan),
        load_kwh=("load_power_w", lambda s: float(s.dropna().sum() * WH_PER_W) if s.notna().any() else np.nan),
        grid_kwh=("grid_power_w", lambda s: float(s.dropna().sum() * WH_PER_W)),
        pv_kwh=("pv_power_w", lambda s: float(s.dropna().sum() * WH_PER_W) if s.notna().any() else np.nan),
        min_soc=("battery_soc_pct", "min"),
        max_soc=("battery_soc_pct", "max"),
        mean_temp_c=("battery_temp_c", "mean"),
        latest_soh_pct=("battery_soh_pct", "last"),
        mean_imb_mv=("cell_imbalance_mv", "mean"),
        e01_count=("is_e01", "sum"),
        e03_count=("is_e03", "sum"),
        e04_count=("is_e04", "sum"),
        e05_count=("is_e05", "sum"),
    )
    daily["dod_pct"] = (daily["max_soc"] - daily["min_soc"]).round(1)
    for c in ["avg_load_w", "p95_load_w", "load_kwh", "grid_kwh", "pv_kwh", "mean_temp_c", "mean_imb_mv"]:
        daily[c] = daily[c].round(2)
    return daily


def build_monthly_fleet_metrics(daily_df: pd.DataFrame, devices: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily device metrics into monthly fleet trends."""
    m = daily_df.merge(devices[["device_id", "system_type", "battery_chemistry"]], on="device_id", how="left")
    m["month"] = m["date"].str.slice(0, 7)
    monthly = m.groupby("month", as_index=False).agg(
        active_devices=("device_id", "nunique"),
        total_load_kwh=("load_kwh", "sum"),
        total_pv_kwh=("pv_kwh", "sum"),
        total_grid_kwh=("grid_kwh", "sum"),
        total_outage_hours=("outage_minutes", lambda s: round(float(s.sum()) / 60.0, 1)),
        avg_lfp_soh=("latest_soh_pct", "mean"),
        total_faults=("e01_count", lambda s: int(s.sum())),
    )
    monthly["total_faults"] = (
        m.groupby("month")[["e01_count", "e03_count", "e04_count", "e05_count"]].sum().sum(axis=1).values
    )
    for c in ["total_load_kwh", "total_pv_kwh", "total_grid_kwh", "avg_lfp_soh"]:
        monthly[c] = monthly[c].round(2)
    return monthly


def extract_outage_episodes(clean_df: pd.DataFrame, devices: pd.DataFrame) -> pd.DataFrame:
    """Extract contiguous outage episodes (<50V) with duration in minutes."""
    area_map = dict(zip(devices["device_id"], devices["area"]))
    episodes = []
    for did, g in clean_df.groupby("device_id", sort=True):
        g = g.sort_values("timestamp")
        out = (g["grid_voltage_v"] < OUTAGE_V_THRESH).to_numpy()
        ts = g["timestamp"].to_numpy()
        dt_ok = np.r_[True, (np.diff(ts) <= np.timedelta64(10, "m"))]
        cur_len = 0
        for i in range(len(out)):
            if out[i]:
                if cur_len > 0 and dt_ok[i]:
                    cur_len += 1
                else:
                    if cur_len > 0:
                        episodes.append((did, area_map[did], cur_len * 5))
                    cur_len = 1
            else:
                if cur_len > 0:
                    episodes.append((did, area_map[did], cur_len * 5))
                    cur_len = 0
        if cur_len > 0:
            episodes.append((did, area_map[did], cur_len * 5))
    return pd.DataFrame(episodes, columns=["device_id", "area", "duration_min"])


def build_area_analytics(
    clean_df: pd.DataFrame, devices: pd.DataFrame, features: pd.DataFrame
) -> list[dict]:
    """Compute Bengaluru area-level metrics, 5-min histograms, tiers, and coordinates."""
    ep_df = extract_outage_episodes(clean_df, devices)
    max_bucket = int(ep_df["duration_min"].max())
    all_buckets = list(range(5, max_bucket + 5, 5))

    coords = devices.groupby("area")[["lat", "lon"]].mean().round(5)
    merged = features.merge(devices[["device_id", "lat", "lon"]], on="device_id", how="left")

    area_rows = []
    for area, grp in merged.groupby("area"):
        unit_years = float(grp["observed_days"].sum() / 365.0)
        ep_a = ep_df[ep_df["area"] == area]
        n_ep = len(ep_a)
        outage_hrs_yr = float(grp["outage_hours"].sum() / unit_years)
        events_yr = float(n_ep / unit_years)
        med_min = float(ep_a["duration_min"].median()) if n_ep else 0.0
        gt_1h_yr = float((ep_a["duration_min"] > 60).sum() / unit_years)

        rep_grp = grp[grp["reports_faults"]]
        rep_uy = float(rep_grp["observed_days"].sum() / 365.0) if len(rep_grp) else np.nan
        e05_total = int(grp["fault_E05"].dropna().sum())
        e05_rep_yr = float(e05_total / rep_uy) if pd.notna(rep_uy) else 0.0
        brownout_yr = float(grp["brownout_hours"].sum() / unit_years)

        tier = 1 if outage_hrs_yr >= 80.0 else (2 if outage_hrs_yr >= 35.0 else 3)
        vc = ep_a["duration_min"].value_counts()
        hist = {
            str(b): round(int(vc.get(b, 0)) / unit_years, 4)
            for b in all_buckets
            if int(vc.get(b, 0)) > 0
        }

        area_rows.append(
            {
                "area": area,
                "area_type": grp["area_type"].iloc[0],
                "n_units": int(len(grp)),
                "n_reporting_faults": int(len(rep_grp)),
                "lat": float(coords.loc[area, "lat"]),
                "lon": float(coords.loc[area, "lon"]),
                "tier": tier,
                "outage_hours_per_unit_yr": round(outage_hrs_yr, 1),
                "outage_events_per_unit_yr": round(events_yr, 1),
                "median_outage_min": round(med_min, 1),
                "outages_gt_1h_per_unit_yr": round(gt_1h_yr, 1),
                "e05_total_reported": e05_total,
                "e05_per_reporting_unit_yr": round(e05_rep_yr, 1),
                "brownout_hours_per_unit_yr": round(brownout_yr, 1),
                "type_mix": grp["system_type"].value_counts().to_dict(),
                "histogram_min_per_unit_yr": hist,
            }
        )

    return sorted(area_rows, key=lambda x: (-x["outage_hours_per_unit_yr"], x["area"]))
