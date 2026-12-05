"""Gateway 1.x and 2.x schema normalisation."""

from __future__ import annotations

import numpy as np
import pandas as pd

FW2_COLUMNS = [
    "device_id",
    "timestamp",
    "grid_voltage_v",
    "grid_power_w",
    "pv_power_w",
    "load_power_w",
    "battery_voltage_v",
    "battery_current_a",
    "battery_soc_pct",
    "battery_soh_pct",
    "battery_temp_c",
    "cell_imbalance_mv",
    "battery_status",
    "fault_code",
    "cycle_count",
]

FW1_RENAME = {
    "unit": "device_id",
    "ts": "timestamp",
    "vac_in": "grid_voltage_v",
    "p_grid": "grid_power_w",
    "p_pv": "pv_power_w",
    "p_out": "load_power_w",
    "vbat": "battery_voltage_v",
    "ibat": "battery_current_a",
    "soc": "battery_soc_pct",
    "soh": "battery_soh_pct",
    "tbat": "battery_temp_c",
    "dv_cell": "cell_imbalance_mv",
    "state": "battery_status",
    "err": "fault_code",
    "cyc": "cycle_count",
}

FW1_STATE_MAP = {
    "IDLE": "idle",
    "CHG": "charging",
    "DSG": "discharging",
}


def map_fw1_fault(val: float) -> str | None:
    """Map integer fw 1.x fault codes to E00-style codes; preserve NaN for non-reporting units."""
    if pd.isna(val):
        return None
    return f"E{int(val):02d}"


def normalize_fw1_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Convert a fw 1.x CSV DataFrame to the unified fw 2.x schema."""
    out = df.copy()
    out["unit"] = out["unit"].astype(str).str.replace(r"^([A-Z]+)(\d+)$", r"\1-\2", regex=True)

    # UTC epoch seconds -> naive IST datetime64[us]
    out["ts"] = (
        pd.to_datetime(out["ts"], unit="s", utc=True)
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
        .astype("datetime64[us]")
    )

    unknown_states = set(out["state"].dropna().unique()) - set(FW1_STATE_MAP)
    if unknown_states:
        raise ValueError(f"Unexpected fw 1.x states: {unknown_states}")
    out["state"] = out["state"].map(FW1_STATE_MAP)

    # Invert battery current sign (fw 1.x + = charging -> fw 2.x + = discharging)
    out["ibat"] = -out["ibat"]

    # Blank -40 F sentinel before Fahrenheit -> Celsius conversion (-40 F == -40 C)
    sent_mask = out["tbat"].notna() & ((out["tbat"] <= -40.0) | (out["tbat"] >= 185.0))
    n_sent_temp = int(sent_mask.sum())
    out.loc[sent_mask, "tbat"] = np.nan
    out["tbat"] = ((out["tbat"] - 32.0) * (5.0 / 9.0)).round(1)

    undoc_codes = out["err"].dropna()
    undoc_counts = {
        f"E{int(k):02d}": int(v)
        for k, v in undoc_codes.value_counts().items()
        if int(k) not in (0, 1, 3, 5)
    }
    out["err"] = out["err"].map(map_fw1_fault)

    out = out.rename(columns=FW1_RENAME)[FW2_COLUMNS]
    meta = {"sentinel_temp_blanked": n_sent_temp, "undocumented_fault_codes": undoc_counts}
    return out, meta


def normalize_fw2_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Parse timestamps and blank sentinel temperatures on fw 2.x DataFrames."""
    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce").astype("datetime64[us]")
    sent_mask = out["battery_temp_c"].notna() & (
        (out["battery_temp_c"] <= -40.0) | (out["battery_temp_c"] >= 85.0)
    )
    n_sent_temp = int(sent_mask.sum())
    out.loc[sent_mask, "battery_temp_c"] = np.nan
    return out[FW2_COLUMNS], {"sentinel_temp_blanked": n_sent_temp, "undocumented_fault_codes": {}}
