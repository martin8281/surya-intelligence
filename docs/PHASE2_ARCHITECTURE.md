# Phase 2 — Solution Architecture ("SURYA INTELLIGENCE")

**Tagline:** *From Data to Decisions. Smarter Energy for a Brighter Tomorrow.*

---

## 1. System Architecture Diagram

```mermaid
flowchart LR
  RAW["Raw Data (silent_fleet_data: 54 CSVs, devices.csv, catalogue.csv)"] --> PIPE["Data Pipeline (Python / Pandas: normalize, validate, features, aggregate)"]
  PIPE --> PARQ["Clean Parquet + Daily/Device Summaries (data/processed/)"]
  PIPE --> PG["PostgreSQL / SQLite (SQLAlchemy ORM)"]
  PARQ --> AI["AI & Engineering Engine (Rules + IsolationForest + KMeans + Advisor + LLM Explainer)"]
  PG --> API["FastAPI REST Backend (/api/*)"]
  AI --> API
  API --> UI["White-First React + TypeScript + Tailwind + Recharts + Leaflet SPA"]
```

### Provenance & Epistemic Separation
Every API response and UI component tags values into one of six provenance badges:
1. `measured` — direct telemetry from `clean_telemetry.parquet`
2. `calculated` — deterministic engineering formulas (`kWh`, `outage_hours`, `DoD`, `SOH_slope`)
3. `predicted` — ML outputs (`IsolationForest` anomaly score, `KMeans` usage cluster)
4. `llm_explanation` — structured plain-language narratives generated strictly from verified JSON evidence (optional OpenAI/Gemini key via env var, with deterministic evidence-grounded template fallback when offline)
5. `user_assumption` — customer inputs (bill, budget, roof size, appliance list, existing backup)
6. `external_reference` — tariff (`₹6.15/kWh`), PM Surya Ghar subsidy tiers, battery lifespans

---

## 2. Database Schema (PostgreSQL via SQLAlchemy)

Defined in `backend/app/models/entities.py` (`DATABASE_URL` defaults to PostgreSQL in `docker-compose.yml` and falls back to local SQLite `data/surya.db` for standalone dev/CI without Docker):

* `products` — `sku` (PK), `category`, `product_name`, `rated_va`, `rated_w`, `system_voltage_v`, `wave_type`, `solar_input`, `max_pv_wp`, `smart_app`, `usable_kwh`, `price_inr`, `description`
* `devices` — `device_id` (PK), `system_type`, `sku` (FK), `model`, `rated_va`, `rated_w`, `wave_type`, `system_voltage_v`, `battery_chemistry`, `battery_capacity_ah`, `pv_capacity_wp`, `output_priority`, `charger_priority`, `install_date`, `battery_install_date`, `detected_replacement_date`, `true_battery_age_months`, `area`, `city`, `area_type`, `lat`, `lon`, `gateway_fw`, `app_connected`
* `device_features` — 1 row per unit with calculated telemetry KPIs (`observed_days`, `outage_hours`, `outage_events`, `brownout_hours`, `reports_faults`, `fault_E01..E05`, `mean_load_w`, `p95_load_w`, `avg_daily_load_kwh`, `avg_daily_grid_kwh`, `avg_daily_pv_kwh`, `solar_yield`, `daily_dod_pct`, `mean_battery_temp_c`, `latest_soh_pct`, `soh_slope_per_month`, `mean_cell_imbalance_mv`, `midday_grid_w`, `pct_full_11am`, `night_chg_pct`)
* `device_daily_metrics` — daily per-unit aggregates (`device_id`, `date`, `avg_load_w`, `p95_load_w`, `load_kwh`, `grid_kwh`, `pv_kwh`, `outage_minutes`, `min_soc`, `max_soc`, `dod_pct`, `mean_temp_c`, `latest_soh_pct`, `mean_imb_mv`, `e01..e05` counts) for fast interactive charts without scanning 5.65M rows per request
* `data_quality_events` — `id`, `stage`, `device_id`, `issue_type`, `affected_count`, `action_taken`, `details_json`
* `fault_events` — `id`, `device_id`, `fault_code`, `readings_count`, `first_seen`, `last_seen`, `scope` (`pre_replacement` / `current`)
* `anomaly_events` — `id`, `device_id`, `model_name`, `anomaly_score`, `is_anomaly`, `cluster_id`, `cluster_label`, `top_drivers_json`
* `service_cases` — `id`, `device_id` (FK), `priority` (`Critical`/`High`/`Medium`/`Low`), `risk_score`, `main_issue`, `evidence_json`, `recommended_action`, `call_script`, `status` (`Open`/`Contacted`/`Scheduled`/`Resolved`), `assigned_technician`, `scheduled_date`, `updated_at`
* `service_notes` — `id`, `case_id` (FK), `author`, `note`, `created_at`
* `area_analytics` — `area` (PK), `area_type`, `n_units`, `lat`, `lon`, `tier`, `outage_hours_per_unit_yr`, `outage_events_per_unit_yr`, `median_outage_min`, `outages_gt_1h_per_unit_yr`, `e05_per_rep_unit_yr`, `brownout_hours_per_unit_yr`, `opportunity_score`, `histogram_json`, `recommended_sku`, `rationale`
* `financial_assumptions` — `key` (PK), `value`, `unit`, `source_type`, `description`
* `customer_scenarios` — `id`, `created_at`, `area`, `inputs_json`, `load_calc_json`, `best_fit_kind`, `options_json`
* `audit_logs` — `id`, `actor`, `action`, `entity_id`, `details`, `created_at`

*(Note: Full 5.65M 5-minute rows live in `data/processed/clean_telemetry.parquet` and raw CSVs remain untouched in `data/raw/`, avoiding bloating PostgreSQL with 5.65M duplicate raw rows while supporting on-demand 5-min slicing for any `device_id` + date range.)*

---

## 3. REST API Design (FastAPI)

* **Overview:** `GET /api/overview`, `GET /api/overview/trends`
* **Devices:** `GET /api/devices`, `GET /api/devices/{device_id}`, `GET /api/devices/{device_id}/telemetry`, `GET /api/devices/{device_id}/health`
* **Battery IQ:** `GET /api/battery/{device_id}`, `GET /api/battery/{device_id}/trends`, `GET /api/battery/{device_id}/faults`
* **Service Center:** `GET /api/service/priorities`, `GET /api/service/{device_id}`, `POST /api/service/cases`, `PATCH /api/service/cases/{case_id}`
* **Energy Intelligence:** `GET /api/energy/{device_id}`, `GET /api/energy/{device_id}/profile`, `GET /api/energy/{device_id}/flows`, `POST /api/energy/{device_id}/complaint`
* **Market Intelligence:** `GET /api/market/areas`, `GET /api/market/areas/{area}`, `GET /api/market/rankings`, `GET /api/market/recommendations`
* **Buying Advisor:** `GET /api/advisor/products`, `POST /api/advisor/evaluate`, `POST /api/advisor/compare`, `GET /api/advisor/demonstrations/{device_id}`, `GET /api/advisor/report/{scenario_id}`, `GET /api/advisor/report/{scenario_id}/pdf`

---

## 4. AI/ML Methodology

1. **Layer 1 — Deterministic Engineering Rules:**
   - System-type isolated comparisons (`home_ups` vs `home_ups`, `solar_hybrid` vs `solar_hybrid`, `grid_tie_solar` benchmark).
   - Pre- vs post-replacement fault isolation (`SV-0004`, `SV-0035`, `SV-0054`).
   - Silent overload detection via `load_power_w > rated_w` for the 18 non-reporting `home_ups` models.
2. **Layer 2 — Unsupervised ML (Scikit-learn):**
   - `IsolationForest` (contamination=0.15, standardized per-system-type feature matrices) to detect multi-dimensional statistical outliers across `home_ups` and `solar_hybrid` cohorts independently.
   - `KMeans` (k=3 per cohort) to segment usage archetypes (`Light Backup / Low Draw`, `Heavy Cycling / Undersized`, `High-Load / Overworked`).
   - Explicit limitation: **No supervised failure-date classifier is trained** because the dataset contains zero labeled end-of-life failure timestamps (only 4 replacement resets).
3. **Layer 3 — Evidence-Grounded Explanation Engine:**
   - Formats structured engineering + ML evidence into management summaries, customer scripts, technician checklists, and complaint investigations; optionally routes through an LLM client if `LLM_API_KEY` is configured, with strict numeric verification and deterministic offline fallback.

---

## 5. White-First Enterprise UI/UX Layout

* **Palette:** Primary `#FFFFFF`, Secondary `#F7F9FC`, Text `#14213D`, Secondary `#64748B`, Primary Accent `#2563EB`, Teal `#0D9488`, Success `#16A34A`, Warning `#F59E0B`, Critical `#DC2626`, Borders `#E5EAF1`.
* **Shell:** Fixed left sidebar (`Fleet Overview`, `Battery IQ`, `Energy Intelligence`, `Market Intelligence`, `Smart Buying Advisor`, `Service Center`, `Settings`) + top bar (global search, date range filter, notifications bell, breadcrumbs) + responsive mobile drawer.
