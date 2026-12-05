# Phase 1 — Dataset Audit Report ("The Silent Fleet")

**Project:** SURYA INTELLIGENCE (`InferWorks Hackathon 2026`)  
**Source Period:** `2025-05-01 00:00:00` to `2026-04-30 23:55:00` IST (5-minute snapshots)

---

## 1. Dataset Inventory

| Artifact | Scope | Format / Size | Key Observations |
|---|---|---|---|
| `devices.csv` | 54 connected units (`SV-0001`..`SV-0054`) | CSV (55 lines incl. header) | Commissioning metadata, location, firmware, installer-entered priorities (5 hybrids missing `output_priority`/`charger_priority`; 4 `grid_tie_solar` units have blank battery/voltage fields). |
| `catalogue.csv` | 26 SKUs (`home_ups`, `solar_hybrid`, `grid_tie_solar`, `battery`, `solar_kit`, `service`) | CSV (27 lines incl. header) | Indicative INR prices incl. GST, excl. government subsidy. 16 `home_ups` units with `smart_app=False` show `app_connected=True` (external gateway link). |
| `data_dictionary.md` | Field definitions & fault codes `E00`–`E06` | Markdown | Explicitly warns that `all_devices.parquet` covers only `fw 2.x`, and `fw 1.x` uses an undocumented schema. Readings are **instantaneous snapshots**, not averages. |
| `telemetry/SV-0001.csv`..`SV-0054.csv` | All 54 units (`5,658,105` raw rows total) | 54 CSVs | 12 units use `fw 1.x` (`1,256,935` rows); 42 units use `fw 2.x` (`4,401,170` rows). |
| `telemetry/all_devices.parquet` | **42 units only** (`fw 2.x`) | Parquet (`4,401,170` rows) | **Silently excludes all 12 `fw 1.x` units** (22.2% of fleet, including 9 of 25 `home_ups` units) and contains uncleaned raw anomalies (clock resets, duplicates, sentinels). |

---

## 2. Device Inventory & Gateway Distribution

* **Total units:** **54** (100% in Bengaluru across **12 areas** and **5 area types**: Residential `16`, Commercial `15`, IT Corridor `12`, Mixed `7`, Semi-Urban `4`).
* **By `system_type`:**
  * `home_ups`: **25** (all `lead_acid` tubular batteries: 100 Ah or 150 Ah; 12V, 24V, or 48V)
  * `solar_hybrid`: **25** (all `lfp` batteries: 50 Ah, 100 Ah, 200 Ah, or 300 Ah; PV `400 Wp`–`5,000 Wp`)
  * `grid_tie_solar`: **4** (`battery_chemistry=none`, PV `3,000 Wp`–`5,000 Wp`, no load/battery telemetry)
* **By `gateway_fw`:**
  * **`1.x` (12 units):** `1.4.2` (`7`), `1.3.8` (`5`) — comprises `9` `home_ups` and `3` `solar_hybrid` (`SV-0016`, `SV-0023`, `SV-0032`).
  * **`2.x` (42 units):** `2.3.1` (`34`), `2.2.0` (`8`) — comprises `22` `solar_hybrid`, `16` `home_ups`, and `4` `grid_tie_solar`.
* **Fault reporting capability:**
  * `36` units report `fault_code` (`25` `solar_hybrid`, `4` `grid_tie_solar`, and `7` smart `home_ups`: `ARIA-CONNECT-1650`, `ARIA-CONNECT-3750`, `ARIA-PRO-2250`).
  * `18` basic `home_ups` units (`ARIA-800`, `ARIA-1100`, `ARIA-PRO-1000`, `ARIA-PRO-1100`, `ARIA-MAX-1600`) **never report fault codes** (`100% NaN`), even during severe overloads or voltage brownouts.

---

## 3. Data-Quality Report (Observed Across All 54 Raw CSVs)

| Issue Category | Scope / Count | Details & Impact |
|---|---|---|
| **Gateway 1.x schema mismatch** | 12 units (`1,256,935` rows) | Columns `ts,unit,state,soc,vbat,ibat,tbat,vac_in,p_out,p_grid,p_pv,soh,dv_cell,err,cyc`. UTC epoch seconds, Fahrenheit `tbat`, inverted `ibat` sign (`+` = charging), abbreviated `state` (`IDLE`/`CHG`/`DSG`), unhyphenated `SV0001`, integer `err`. |
| **Clock resets / absurd dates** | `240` rows (`SV-0054`) | `2000-01-01 00:00:00` to `19:55:00` right after a mid-year battery replacement on `2025-10-19`. |
| **Duplicate rows & overlapping timestamps** | `7,394` rows (`7,386` exact + `8` overlap) | `7,386` exact duplicate rows across `43` units (`1,582` fw 1.x, `5,804` fw 2.x), plus `8` non-exact overlapping timestamps (`00:00`–`00:35` on `2026-02-02`) in `SV-0015` from a 35-min backwards clock jump. |
| **Impossible `SOC > 100%`** | `86` rows (`20` fw 1.x, `66` fw 2.x) | All equal to `255.0` (uint8 `0xFF` sentinel). Blanked to `NaN` while preserving rows. |
| **Sentinel battery temperatures** | `113` rows (`30` fw 1.x, `83` fw 2.x) | All equal to `-40.0` (`-40 °F == -40 °C`). Blanked to `NaN` while preserving rows. |
| **Stale `battery_install_date` (mid-year swaps)** | `4` units (`SV-0004`, `SV-0035`, `SV-0037`, `SV-0054`) | All 4 show simultaneous midnight reset of `cycle_count -> 0` and `battery_soh_pct -> 100.0%` (`SV-0035` on `2025-08-29`, `SV-0054` on `2025-10-19`, `SV-0037` on `2025-11-05`, `SV-0004` on `2026-01-24`). |
| **Telemetry gaps > 30 minutes** | `5` gaps fleet-wide | `4` are gateway Wi-Fi drops (`SV-0002`, `SV-0012`, `SV-0015`, `SV-0029`) with normal `214–231 V` mains before and after; `1` (`SV-0054`) corresponds to the 240 dropped year-2000 rows. **Missing rows are NOT outages.** |
| **Undocumented `fw 1.x` error codes** | `235` rows (`117` `err=17`, `118` `err=33`) | Observed on `SV-0016`, `SV-0023`, `SV-0032` during normal operation; preserved as `E17`/`E33` and flagged rather than mapped to `E00`–`E06`. |
| **Installer metadata mismatches** | `5` blank priorities; conflicting `output_priority` | `SV-0002` says `solar_first` yet draws `1,150 W` midday from grid (`0.015` yield); `SV-0035` says `utility_first` yet draws `20 W` midday and achieves `91.7%` solar coverage. |

---

## 4. Normalisation Plan

1. **Ingest all 54 CSVs directly** (never rely on `all_devices.parquet` alone).
2. **Standardise `fw 1.x` to `fw 2.x` schema:**
   - Rename all 15 columns to `data_dictionary.md` names.
   - `unit`: insert hyphen (`SV0001 -> SV-0001`).
   - `ts`: convert Unix UTC seconds → `Asia/Kolkata` (IST), verified via solar PV generation window (`06:00–17:00 IST`, peaking at noon).
   - `state`: map `IDLE/CHG/DSG -> idle/charging/discharging`.
   - `ibat`: flip sign (`-ibat`), verified against charging (`< 0 A`) and discharging (`> 0 A`) states.
   - `tbat`: blank `-40.0` sentinel first, then convert Fahrenheit to Celsius `(F - 32) * 5 / 9`, verified against `fw 2.x` (`27.31 °C` vs `27.65 °C` mean).
   - `err`: map `0/1/3/5 -> E00/E01/E03/E05`, preserve `E17`/`E33`, keep `NaN` for non-reporting models.
3. **Clean & validate:** Drop out-of-period clock resets (`240`), drop exact + timestamp-overlap duplicates (`7,394`), blank `SOC > 100` (`86`) and `-40` temps (`113`) without dropping rows, preserve `NaN` where sensors do not exist, and derive `true_battery_install_date` from cycle/SOH resets.
4. **Integrate energy properly:** Convert 5-minute instantaneous watts to kWh via `(W × 5/60) / 1000`, using timestamp-aware gap handling so Wi-Fi drops are excluded from outage hours.

---

## 5. Initial Analytical Findings

* **Solar benchmark:** The 4 `grid_tie_solar` units average **`4.10 kWh/kWp/day`** (`4.098` unweighted, `4.103` kWp-weighted).
* **Idle solar systems:** `SV-0002`, `SV-0018`, and `SV-0021` (`3 kWp` each) generate `0.015–0.042 kWh/kWp/day` (`0.04–0.13 kWh/day` vs `~12.3` expected) while drawing `406–1,150 W` from grid midday — yet output up to `1,182–2,050 W` solar during outages (`utility_first` / inverter mode lock).
* **Undersized `50 Ah` hybrid batteries:** `SV-0004`, `SV-0013`, `SV-0017`, `SV-0019`, `SV-0038`, `SV-0044` cycle `71–85%` DoD daily, curtail afternoon solar (`1.73–2.55` yield), and degrade rapidly (`-0.55` to `-0.70` SOH pts/month).
* **Silent overloads & hot lead-acid batteries:** `6` non-reporting `home_ups` units cross rated watts `1,593–5,371` times (`SV-0011` and `SV-0036` run `~3 °C` hotter than normal-load peers).
* **Area outage disparity:** Ranges **`56×`** across Bengaluru from `3.2 hrs/unit/yr` (Indiranagar) to `178.9 hrs/unit/yr` (Peenya Industrial Area).
