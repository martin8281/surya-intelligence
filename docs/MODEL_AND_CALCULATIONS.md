# Model & Calculation Methodology

## 1. Energy Integration & Outages
- **5-minute energy:** Each snapshot reading represents a 5-minute interval: `E_kwh = (Power_W * (5 / 60)) / 1000`.
- **Outages vs missing data:** `grid_voltage_v < 50 V` defines a mains outage (`0` readings exist between `50 V` and `155.8 V`). Missing readings (>30 min gaps: 4 Wi-Fi drops + 1 clock reset) are **never** counted as outages.
- **Brownouts:** `50 <= grid_voltage_v < 180 V`.

## 2. Battery Metrics & Mid-Year Replacements
- **Daily DoD (%):** Mean daily `(max_soc - min_soc)` across observed days.
- **Replacement detection:** Simultaneous `cycle_count` reset (`diff < -10`) and `battery_soh_pct` jump to `100.0%` identifies 4 swaps (`SV-0004`, `SV-0035`, `SV-0037`, `SV-0054`). SOH slope (OLS points/month) and current `E04` faults are evaluated **strictly post-replacement**.
- **Lead-acid units:** Lack BMS SOH and cell-voltage sensors; SOH/imbalance are kept `null` and never fabricated.

## 3. Calibrated Risk Score (0–100) & Unsupervised ML
- Additive transparent engineering weights: Idle PV (`+45`), Critical/High overload (`+40`/`+25`), Fast LFP ageing (`+35`/`+25`), Cell imbalance (`+30`/`+20`), Hot lead-acid (`+25`), Solar wasted (`+20`), Old lead-acid (`+18`/`+10`), Small battery (`+15`), Poor mains (`+10`).
- **ML Layer:** `IsolationForest(contamination=0.20)` and `KMeans(k=3)` fit separately on `solar_hybrid` (`25` units) and `home_ups` (`25` units). No supervised failure-date predictor is trained because zero labeled end-of-life failure timestamps exist.

## 4. Market Opportunity Score (0–100)
`Score = 100 * (0.40 * OutageHoursNorm + 0.25 * CutsOver1HrNorm + 0.15 * BrownoutHoursNorm + 0.20 * FleetUpsellShare)`

## 5. Smart Buying Advisor Physics & Financials
- **Backup minutes:** `usable_kwh * 0.85 / (avg_load_w / 1000) * 60`
- **Dark hours/year:** Replays area 5-min outage histogram: `sum(freq_d * max(0, d - backup_min) / 60)`
- **Solar benchmark:** `4.098 kWh/kWp/day` measured across the 4 Grid-Tie units (`80%` self-use Grid-Tie, `95%` Hybrid, capped at home consumption).
- **Subsidy (residential panels only):** `₹30,000/kW` first 2 kW + `₹18,000` 3rd kW, cap `₹78,000`.
- **5-Year Cost:** `InitialInvestment + BatteryReplacementsIn5Yrs + 5 * (BaseAnnualBill - NetAnnualSavings)` (lead-acid includes 1 swap at `3.5 yrs`; LFP `8 yrs` has `0` swaps). Payback returns `N/A` whenever monthly net savings <= `0`.
