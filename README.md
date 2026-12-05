# SURYA INTELLIGENCE — InferWorks Hackathon 2026 ("The Silent Fleet")

**Tagline:** *From Data to Decisions. Smarter Energy for a Brighter Tomorrow.*

SURYA INTELLIGENCE is a full-stack energy intelligence and decision-support platform built on 5.65 million 5-minute telemetry readings across 54 connected Suryavolt units in Bengaluru (`May 2025 – Apr 2026`).

## Architecture & Modules

- **Phase 1–3 (`data_pipeline/`):** Ingests all 54 unit CSVs (standardising legacy `fw 1.x` UTC epochs, °F temperatures, inverted current signs, unhyphenated IDs, and `IDLE/CHG/DSG` states into `fw 2.x`), drops `240` clock-reset rows and `7,394` duplicates, blanks `86` `SOC > 100` and `113` `-40°` sentinels, detects `4` mid-year battery swaps, and distinguishes `4` Wi-Fi drops from real power cuts.
- **Phase 4 (`ai_engine/`):**
  - `battery_iq/`: Cohort-isolated engineering rules + `IsolationForest` / `KMeans` outlier & archetype segmentation.
  - `energy_intelligence/`: Timestamp-aware energy flows (`(W × 5/60)/1000` kWh) + 5 complaint investigation workflows.
  - `market_intelligence/`: Transparent 0–100 area opportunity score across 12 Bengaluru areas + product recommendations.
  - `buying_advisor/`: Guided load sizing, solar analysis (`4.098 kWh/kWp/day` benchmark), 5-option financial comparison (`Option A`–`Option E`, including `"Buy nothing"`), 3 real household demonstrations (`SV-0011`, `SV-0004`, `SV-0035`), and ReportLab PDF export.
- **Phase 5 (`backend/`):** FastAPI + SQLAlchemy ORM (PostgreSQL in Docker Compose; SQLite fallback locally) with full persistence for Service Center tickets/notes and Advisor scenarios.
- **Phase 6 (`frontend/`):** White-first enterprise React + TypeScript + Tailwind CSS + Recharts + Leaflet SPA.

## Quick Local Run

1. **Run Data Pipeline** (generates `data/processed/` and `data/reports/`):
   ```bash
   python -m data_pipeline.run_all
   ```
2. **Start FastAPI Backend:**
   ```bash
   uvicorn backend.app.main:app --reload --port 8000
   ```
3. **Start React Frontend:**
   ```bash
   cd frontend && npm install && npm run dev
   ```
4. **Run Tests:**
   ```bash
   python -m pytest -v
   ```
5. **Docker Compose (PostgreSQL + Backend + Frontend):**
   ```bash
   docker compose up --build
   ```
