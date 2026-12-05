"""Device-level analytical feature engineering from cleaned telemetry."""

from __future__ import annotations

import numpy as np
import pandas as pd

OUTAGE_VOLTAGE_THRESHOLD_V = 50.0
BROWNOUT_HIGH_V = 180.0
READINGS_PER_DAY = 288.0
WH_PER_W_READING = (5.0 / 60.0) / 1000.0
DAYS_PER_MONTH = 30.4375


def ols_slope_per_month(ts: pd.Series, values: pd.Series) -> float:
    tmp = pd.DataFrame({"date": ts.dt.floor("D"), "val": values}).dropna()
    daily = tmp.groupby("date", as_index=False)["val"].mean()
    if len(daily) < 2:
        return np.nan
    x = (daily["date"] - daily["date"].iloc[0]).dt.total_seconds().to_numpy() / (86400.0 * DAYS_PER_MONTH)
    y = daily["val"].to_numpy(dtype=float)
    denom = np.sum((x - x.mean()) ** 2)
    return float(np.sum((x - x.mean()) * (y - y.mean())) / denom) if denom > 0 else np.nan


def compute_device_features(clean_df: pd.DataFrame, devices: pd.DataFrame) -> pd.DataFrame:
    """Compute one comprehensive feature row per device."""
    df = clean_df.copy()
    df["hour"] = df["timestamp"].dt.hour
    df["date"] = df["timestamp"].dt.floor("D")

    rows = []
    for dev in devices.sort_values("device_id").itertuples(index=False):
        did = dev.device_id
        g = df[df["device_id"] == did].sort_values("timestamp")
        n_rows = len(g)
        obs_days = n_rows / READINGS_PER_DAY

        outage_mask = g["grid_voltage_v"] < OUTAGE_VOLTAGE_THRESHOLD_V
        outage_hours = round(float(outage_mask.sum() * 5.0 / 60.0), 2)
        outage_events = int((outage_mask & ~outage_mask.shift(1, fill_value=False)).sum())
        brownout_hours = round(
            float(((g["grid_voltage_v"] >= OUTAGE_VOLTAGE_THRESHOLD_V) & (g["grid_voltage_v"] < BROWNOUT_HIGH_V)).sum() * 5.0 / 60.0),
            2,
        )

        reports_faults = bool(g["fault_code"].notna().any())
        if reports_faults:
            fc = g["fault_code"].value_counts()
            e01, e03, e04, e05 = int(fc.get("E01", 0)), int(fc.get("E03", 0)), int(fc.get("E04", 0)), int(fc.get("E05", 0))
        else:
            e01 = e03 = e04 = e05 = pd.NA

        if g["load_power_w"].notna().any():
            load_s = g["load_power_w"].dropna().astype(float)
            mean_load_w = round(float(load_s.mean()), 1)
            p95_load_w = round(float(np.percentile(load_s, 95)), 1)
            max_load_w = int(load_s.max())
            readings_gt_rated = int((load_s > float(dev.rated_w)).sum())
            avg_daily_load_kwh = round(float(load_s.sum() * WH_PER_W_READING / obs_days), 2)
        else:
            mean_load_w = p95_load_w = avg_daily_load_kwh = np.nan
            max_load_w = readings_gt_rated = 0

        grid_s = g["grid_power_w"].dropna().astype(float)
        avg_daily_grid_kwh = round(float(grid_s.sum() * WH_PER_W_READING / obs_days), 2)
        avg_daily_grid_import_kwh = round(float(grid_s.clip(lower=0).sum() * WH_PER_W_READING / obs_days), 2)
        avg_daily_grid_export_kwh = round(float((-grid_s.clip(upper=0)).sum() * WH_PER_W_READING / obs_days), 2)

        mid = g[(g["hour"] >= 10) & (g["hour"] < 15)]
        midday_grid_w = round(float(mid["grid_power_w"].mean()), 1)
        midday_pv_w = round(float(mid["pv_power_w"].mean()), 1) if g["pv_power_w"].notna().any() else np.nan

        if dev.system_type in ("home_ups", "solar_hybrid"):
            bat_soc = g[["date", "battery_soc_pct"]].dropna()
            daily_dod_pct = round(float(bat_soc.groupby("date")["battery_soc_pct"].agg(lambda s: s.max() - s.min()).mean()), 1)
            mean_battery_temp_c = round(float(g["battery_temp_c"].dropna().mean()), 2)
            battery_age_months = float(dev.true_battery_age_months)
            latest_cycle_count = int(g["cycle_count"].dropna().iloc[-1])
        else:
            daily_dod_pct = mean_battery_temp_c = battery_age_months = np.nan
            latest_cycle_count = pd.NA

        if dev.battery_chemistry == "lfp":
            soh_valid = g["battery_soh_pct"].dropna()
            latest_soh_pct = round(float(soh_valid.iloc[-1]), 2)
            if dev.battery_replaced_mid_year:
                rep_dt = pd.Timestamp(dev.true_battery_install_date)
                g_curr = g[g["timestamp"] >= rep_dt]
                soh_slope = round(ols_slope_per_month(g_curr["timestamp"], g_curr["battery_soh_pct"]), 3)
                e04_curr = int((g_curr["fault_code"] == "E04").sum())
                imb_curr = round(float(g_curr["cell_imbalance_mv"].dropna().astype(float).mean()), 1)
                max_imb_curr = int(g_curr["cell_imbalance_mv"].dropna().max())
            else:
                soh_slope = round(ols_slope_per_month(g["timestamp"], g["battery_soh_pct"]), 3)
                e04_curr = e04
                imb_curr = round(float(g["cell_imbalance_mv"].dropna().astype(float).mean()), 1)
                max_imb_curr = int(g["cell_imbalance_mv"].dropna().max())
        else:
            latest_soh_pct = soh_slope = imb_curr = np.nan
            max_imb_curr = np.nan
            e04_curr = pd.NA

        if dev.system_type == "solar_hybrid":
            morn_max = g[g["hour"] < 11].groupby("date")["battery_soc_pct"].max()
            pct_full_11am = round(float((morn_max >= 98.0).mean() * 100.0), 1)
            night_mask = (g["hour"] >= 20) | (g["hour"] < 5)
            night_chg_pct = round(float((g.loc[night_mask, "battery_status"] == "charging").mean() * 100.0), 1)
        else:
            pct_full_11am = night_chg_pct = np.nan

        if dev.pv_capacity_wp > 0 and g["pv_power_w"].notna().any():
            pv_kwh = float(g["pv_power_w"].dropna().astype(float).sum() * WH_PER_W_READING)
            avg_daily_pv_kwh = round(pv_kwh / obs_days, 2)
            solar_yield = round((pv_kwh / obs_days) / (float(dev.pv_capacity_wp) / 1000.0), 3)
            max_pv_w = int(g["pv_power_w"].max())
        else:
            avg_daily_pv_kwh = solar_yield = np.nan
            max_pv_w = 0

        rows.append(
            {
                "device_id": did,
                "system_type": dev.system_type,
                "sku": dev.sku,
                "area": dev.area,
                "area_type": dev.area_type,
                "gateway_fw": dev.gateway_fw,
                "battery_chemistry": dev.battery_chemistry,
                "rated_w": float(dev.rated_w),
                "pv_capacity_wp": float(dev.pv_capacity_wp),
                "battery_capacity_ah": dev.battery_capacity_ah,
                "battery_replaced_mid_year": bool(dev.battery_replaced_mid_year),
                "true_battery_install_date": dev.true_battery_install_date,
                "battery_age_months": battery_age_months,
                "readings_count": n_rows,
                "observed_days": round(obs_days, 2),
                "outage_hours": outage_hours,
                "outage_events": outage_events,
                "brownout_hours": brownout_hours,
                "reports_faults": reports_faults,
                "fault_E01": e01,
                "fault_E03": e03,
                "fault_E04": e04,
                "fault_E04_current_battery": e04_curr,
                "fault_E05": e05,
                "mean_load_w": mean_load_w,
                "p95_load_w": p95_load_w,
                "max_load_w": max_load_w,
                "readings_gt_rated_w": readings_gt_rated,
                "avg_daily_load_kwh": avg_daily_load_kwh,
                "avg_daily_grid_kwh": avg_daily_grid_kwh,
                "avg_daily_grid_import_kwh": avg_daily_grid_import_kwh,
                "avg_daily_grid_export_kwh": avg_daily_grid_export_kwh,
                "midday_grid_w": midday_grid_w,
                "midday_pv_w": midday_pv_w,
                "daily_dod_pct": daily_dod_pct,
                "mean_battery_temp_c": mean_battery_temp_c,
                "latest_soh_pct": latest_soh_pct,
                "soh_slope_per_month": soh_slope,
                "mean_cell_imbalance_mv": imb_curr,
                "max_cell_imbalance_mv": max_imb_curr,
                "latest_cycle_count": latest_cycle_count,
                "pct_full_by_11am": pct_full_11am,
                "night_chg_pct": night_chg_pct,
                "avg_daily_pv_kwh": avg_daily_pv_kwh,
                "solar_yield_kwh_per_kwp_day": solar_yield,
                "max_pv_w": max_pv_w,
            }
        )

    feat_df = pd.DataFrame(rows)
    for col in ["fault_E01", "fault_E03", "fault_E04", "fault_E04_current_battery", "fault_E05", "latest_cycle_count"]:
        feat_df[col] = feat_df[col].astype("Int64")
    return feat_df
