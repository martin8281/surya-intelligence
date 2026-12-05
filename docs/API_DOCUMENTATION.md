# SURYA INTELLIGENCE — REST API Documentation

Base URL: `http://localhost:8000/api` (interactive OpenAPI Swagger UI at `/docs`).

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/overview` | Fleet KPIs, distributions, priority alerts, and data-driven insights |
| `GET` | `/api/overview/trends` | Monthly fleet PV, load, grid, outage, and LFP SOH trends (`start_month`, `end_month`) |
| `GET` | `/api/devices` | Filterable device list (`system_type`, `area`, `search`) |
| `GET` | `/api/devices/{device_id}` | Device metadata, engineered features, assessment, and service report |
| `GET` | `/api/devices/{device_id}/telemetry` | Daily telemetry time series (`start_date`, `end_date`, `limit`) |
| `GET` | `/api/devices/{device_id}/health` | Rule-based + ML health assessment |
| `GET` | `/api/battery/{device_id}` | Battery IQ metrics, assessment, and non-technical field guide |
| `GET` | `/api/battery/{device_id}/trends` | Daily SOH, SOC/DoD, temperature, and cell imbalance trends |
| `GET` | `/api/battery/{device_id}/faults` | Fault summary (isolating pre- vs post-swap `E04`) and daily fault timeline |
| `GET` | `/api/service/priorities` | Prioritised service queue sorted by severity and calibrated risk score |
| `GET` | `/api/service/{device_id}` | Device investigation details and structured AI service report |
| `POST` | `/api/service/cases` | Create or update a service case in DB |
| `PATCH` | `/api/service/cases/{case_id}` | Persist status (`Open`/`Contacted`/`Scheduled`/`Resolved`), technician, date, and service notes |
| `GET` | `/api/energy/{device_id}` | Supported energy flow paths, 24-hr IST profile, and complaint categories |
| `GET` | `/api/energy/{device_id}/profile` | 24-hour IST average load, PV, grid, and SOC profile |
| `GET` | `/api/energy/{device_id}/flows` | Daily average energy flows (`kWh/day`) |
| `POST` | `/api/energy/{device_id}/complaint` | Structured investigation for the 5 customer complaint categories |
| `GET` | `/api/market/areas` | Area-level outage & fleet analytics for all 12 Bengaluru areas |
| `GET` | `/api/market/areas/{area}` | Area summary and device assessments for one Bengaluru area |
| `GET` | `/api/market/rankings` | Area opportunity rankings and formula weights |
| `GET` | `/api/market/recommendations` | Product recommendations per area with evidence and limitations |
| `GET` | `/api/advisor/products` | Full `catalogue.csv` product specification & pricing list |
| `POST` | `/api/advisor/evaluate` | Full Step 1–6 Smart Buying Advisor evaluation (saves scenario to DB) |
| `POST` | `/api/advisor/compare` | Side-by-side comparison across multiple customer scenarios |
| `GET` | `/api/advisor/demonstrations` | Three real household demonstrations (`SV-0011`, `SV-0004`, `SV-0035`) |
| `GET` | `/api/advisor/demonstrations/{device_id}` | Single household demonstration |
| `GET` | `/api/advisor/report/{scenario_id}` | Saved scenario JSON report |
| `GET` | `/api/advisor/report/{scenario_id}/pdf` | Printable customer comparison PDF (`application/pdf`) |
| `GET` | `/api/settings/assumptions` | External financial assumptions and full data-quality audit report |
