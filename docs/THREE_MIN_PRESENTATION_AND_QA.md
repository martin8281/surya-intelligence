# 3-Minute Presentation Outline & Anticipated Judge Q&A

## 3-Minute Pitch Outline
- **0:00 – 0:35 | The Silent Fleet Problem:** Suryavolt has 54 connected Bengaluru units, but `all_devices.parquet` silently drops 12 legacy `fw 1.x` units (22% of the fleet), 18 basic Home UPS models never send fault alerts, and 4 battery replacements made `devices.csv` ages and `E04` totals stale.
- **0:35 – 1:15 | Part 1 & 2 (Service Triage):** Our pipeline cleans 5.65M rows, proves 4 gaps are Wi-Fi drops (not power cuts), and surfaces **21 Urgent / 5 This-Week calls** — catching 3 idle `3 kWp` solar hybrids (`SV-0002`, `SV-0018`, `SV-0021`), 6 silent overloaded Home UPS units (`SV-0011` with 5,371 crossings), and isolating `SV-0004`'s 3,925 pre-swap `E04` faults from its new pack.
- **1:15 – 1:55 | Part 3 (Bengaluru Market Intelligence):** Outages vary **56×** across Bengaluru (`3.2` hrs/yr in Indiranagar vs `178.9` hrs/yr in Peenya). Tier 1 (`Peenya`, `Whitefield`, `Electronic City`) needs Solar Hybrid + 100–300 Ah LFP + stabilisers; Tier 3 (`Indiranagar`–`BTM Layout`) has zero/rare cuts > 1 hr and should lead with bill-saving Grid-Tie Solar.
- **1:55 – 2:40 | Part 4 (Smart Buying Advisor Live Demo):** Show all 3 presets & real household demos (`SV-0011`, `SV-0004`, `SV-0035`) — replaying real 5-min neighbourhood outage histograms against battery backup minutes, proving when Solar Hybrid wins (Whitefield), when budget locks into Home UPS + LFP (Peenya ₹1.5L), and when **Buy nothing** wins honestly (Jayanagar flat / `SV-0035`).
- **2:40 – 3:00 | Part 5 (Honesty & Production Readiness):** Clear separation of measured data, calculated metrics, ML outliers, and user assumptions, backed by FastAPI + PostgreSQL + React + ReportLab PDF export.

---

## Likely Judge Questions & Evidence-Backed Answers
1. **Why not just use `all_devices.parquet`?**
   - It omits all 12 `fw 1.x` units (9 of 25 Home UPS units) and contains 240 year-2000 rows (`SV-0054`), 5,804 duplicates, 66 `SOC=255`, and 83 `-40°C` sentinels.
2. **How did you prove the `fw 1.x` conversions without formal docs?**
   - UTC→IST aligned PV output to `06:00–17:00 IST` peaking at noon; °F→°C matched `fw 2.x` (`27.31°C` vs `27.65°C` mean); negated `ibat` matched charging (`<0 A`) and discharging (`>0 A`).
3. **Why did `SV-0004` show ~3,900 `E04` alerts — should we replace its battery?**
   - No — all 3,925 `E04` alerts occurred **before** its `2026-01-24` battery swap (`0` `E04` since). However, its new `50 Ah` pack is already degrading `-0.70 pts/mo` at `81.5%` DoD, so we must fix battery sizing rather than blame BMS faults.
4. **How do you catch overloaded Home UPS units that don't report `E01`?**
   - 18 basic `home_ups` models never emit fault codes; we compare raw `load_power_w` directly against nameplate `rated_w`, flagging 6 silent units (`SV-0011` crossed `800 W` 5,371 times and ran at `29.7°C`).
5. **Can "Buy nothing" actually win in the Smart Buying Advisor?**
   - Yes — in Tier 3 areas (`Jayanagar`, `Indiranagar`, `SV-0035`), existing backup or short 5–15 min blips keep dark hours low, so buying new hardware increases 5-year cost without benefit.
