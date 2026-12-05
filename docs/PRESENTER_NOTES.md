# SURYA INTELLIGENCE — Hackathon 2026 Presenter Notes

## Slide 1

PRESENTER SCRIPT — SLIDE 1 (30 sec):
"Good afternoon judges. Suryavolt Power Systems has 54 connected units across 12 Bengaluru localities generating over 5.65 million 5-minute telemetry rows — yet service, sales, and showroom teams still operate blind.
SURYA INTELLIGENCE unifies 25 Home UPS systems, 25 Solar Hybrids, and 4 Grid-Tie inverters into one decision platform answering four real business questions:
1. Who should service call BEFORE a failure?
2. Why is each household having trouble, and what should technicians check?
3. Where in Bengaluru should sales push which product?
4. What should each customer actually buy — including when the honest answer is to buy nothing?"

## Slide 2

PRESENTER SCRIPT — SLIDE 2 (Predictive Maintenance):
- Explain the 2 key engineering traps we solved before scoring risk:
  1. Mid-year battery replacements: 4 units (SV-0004, SV-0035, SV-0037, SV-0054) had batteries swapped mid-year without updating metadata. E.g., SV-0004 shows 3,925 E04 cell-imbalance errors in full-year logs, but ZERO E04 errors after its Jan 24, 2026 swap.
  2. Silent Home UPS models: 18 older/basic Home UPS units never emit E01–E05 fault codes. SV-0011 (ARIA-PRO-1000) recorded 5,371 readings above its 800 W rating (max 1,772 W) and runs at 29.7 °C (+2.9 °C warmer than peers) with zero fault codes!
- Additional high-priority calls not shown in the summary table include SV-0038 (Kengeri, 80/100), SV-0036 (Peenya, 75/100 — 29.7 °C + frequent overloads during 178.9h outages), SV-0013 (Kadugodi, 70/100), and SV-0017 (Marathahalli, 70/100).
- Fleet breakdown: 24 Critical, 4 High, 12 Medium, 14 Low.

## Slide 3

PRESENTER SCRIPT — SLIDE 3 (Customer Intelligence):
- Walk through why two owners of the same HELIOS-3750 have completely different experiences:
  1. SV-0002 (Koramangala) has PV yield of 0.015 kWh/kWp/day despite good panels during cuts — because output/charger mode is stuck prioritizing utility, leaving its bill high. (Same on SV-0018 and SV-0021.)
  2. SV-0019 (Whitefield) hits 98% SOC before 11 AM on 87% of days, curtailing afternoon PV to 1.73 vs the 4.10 benchmark because its 50 Ah battery fills too fast.
  3. Crucially: our system explicitly separates CONFIRMED TELEMETRY (load, PV, DoD, E01/E03) from HYPOTHESIS & MISSING DATA (whole-home BESCOM meter, AC wiring on non-backup mains, lead-acid specific gravity). We never claim telemetry proves a customer's monthly bill!

## Slide 4

PRESENTER SCRIPT — SLIDE 4 (Geospatial Sales Intelligence):
- Why we DO NOT rank areas by unit count: Whitefield has 7 units and Peenya has 6, while Indiranagar has 4 — unit count reflects existing footprint, NOT unmet outage demand.
- Transparent Opportunity Score weights: 40% annual outage hours + 25% cuts >1 hour + 15% brownout/voltage stress + 20% upsell/mismatch share (units flagged for overload, small battery, solar wasted, or old pack).
- Exact 12-area scores:
  Tier 1: Peenya Industrial Area (93.3, 178.9h), Whitefield (63.2, 124.5h), Electronic City Phase 1 (46.2, 84.5h).
  Tier 2: Kengeri (40.9, 41.2h), Kadugodi (37.9, 52.5h), Yelahanka (20.4, 38.2h).
  Tier 3: Marathahalli (31.7, 22.2h), BTM Layout (20.6, 26.5h), Koramangala (18.2, 18.9h), Jayanagar (14.6, 9.9h), Sarjapur Road (14.1, 14.3h), Indiranagar (12.7, 3.2h).
- Explicit honesty note: 3–7 units per area is a strong feeder reliability signal, not a full market survey; dealer sales data was not provided.

## Slide 5

PRESENTER SCRIPT — SLIDE 5 (Smart Buying Advisor — Core Slide):
- Walk through how the engine works honestly:
  1. Replays the customer's Bengaluru area 5-minute outage-length histogram against each option's backup runtime (usable kWh × 0.85 / load kW × 60) to compute true "dark hours per year".
  2. Compares 5-year total cost of ownership including lead-acid replacement at 3.5 years vs 8-year LFP life, ₹6.15/kWh tariff, 4.10 kWh/kWp/d solar yield, and PM Surya Ghar panel subsidies (₹30k/kW first 2 kW + ₹18k 3rd kW, cap ₹78k).
- Explain the 3 real fleet examples:
  • SV-0011 (Whitefield): Overworked 800 W UPS (5,371 overload readings). Keeping it risks trips (3.5h dark). Under ₹4,500 bill / ₹2.8L budget / 4 kWp roof assumptions, ARIA-PRO-2250 + 2x BAT-TUB-100 wins on 5-yr cash cost (₹3.38L), just ₹1,219 below HELIOS-3750 + BAT-LFP-48-100 + 4 kWp Solar (₹2.32L upfront, ₹2,913/mo bill saving, ₹3.39L 5-yr net). Changing roof=0 removes solar options cleanly.
  • SV-0004 (Sarjapur Rd): Swapped 50 Ah pack still cycling 81.5% DoD in a low-outage (15h) zone. Buying a ₹2.32L hybrid is overkill; keeping + inspecting/upgrading battery (₹600 config or ₹52.6k LFP) saves ₹1.8L+.
  • SV-0035 (BTM Layout): 97.5% SOH, 48.6% DoD, 0 post-swap faults. BUY NOTHING wins (₹1.32L 5-yr baseline vs ₹1.66L–₹2.03L if buying new; Grid-Tie leaves 26.5h in the dark).

## Slide 6

PRESENTER SCRIPT — SLIDE 6 (Limitations & Closing):
- Exact data-quality audit numbers (if judges ask):
  • 54 raw files -> 5,658,105 raw rows -> 5,650,471 clean rows.
  • 240 clock-reset rows dropped (SV-0054 year-2000 bug), 7,394 duplicates dropped (7,386 exact + 8 overlap).
  • 86 impossible SOC=255% readings blanked; 113 sentinel -40 °C readings blanked.
  • FW 1.x normalization: fixed inverted battery current sign, converted °F to °C, mapped err 0-6 to E00-E06 while keeping E17 (117 rows) and E33 (118 rows) unmapped in audit logs.
  • Missing data != power cut: Gateways stay battery-powered during grid cuts; all 5 gaps >30 min were home Wi-Fi drops (normal 214–231 V before/after) or SV-0054's clock reset.
- Why we didn't train a supervised remaining-useful-life (RUL) date predictor: zero labeled battery end-of-life timestamps exist in the dataset; Cohort IsolationForest + deterministic engineering rules give transparent, defensible anomaly flags instead.
- What next-phase data unlocks even stronger ROI: actual BESCOM monthly bills, net-metering logs, dealer sales volumes, and confirmed technician close-out fault labels.
- Close with the final quote cleanly.
