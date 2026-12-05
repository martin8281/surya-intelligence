"""Battery IQ engineering rules, calibrated priority scoring, and unsupervised ML anomaly detection."""

from __future__ import annotations

import numpy as np
import pandas as pd

try:
    from sklearn.cluster import KMeans as _SklearnKMeans
    from sklearn.ensemble import IsolationForest as _SklearnIsolationForest
    from sklearn.preprocessing import StandardScaler as _SklearnStandardScaler
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


def _standardize(X: np.ndarray) -> np.ndarray:
    if HAS_SKLEARN:
        return _SklearnStandardScaler().fit_transform(X)
    mu = X.mean(axis=0)
    sd = np.where(X.std(axis=0) > 1e-9, X.std(axis=0), 1.0)
    return (X - mu) / sd


def _fit_kmeans(X_scaled: np.ndarray, n_clusters: int = 3, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    if HAS_SKLEARN:
        km = _SklearnKMeans(n_clusters=n_clusters, n_init=10, random_state=seed).fit(X_scaled)
        return km.labels_, km.cluster_centers_
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(X_scaled), size=min(n_clusters, len(X_scaled)), replace=False)
    centers = X_scaled[idx].copy()
    labels = np.zeros(len(X_scaled), dtype=int)
    for _ in range(30):
        dists = np.linalg.norm(X_scaled[:, None, :] - centers[None, :, :], axis=2)
        new_labels = np.argmin(dists, axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for k in range(len(centers)):
            pts = X_scaled[labels == k]
            if len(pts) > 0:
                centers[k] = pts.mean(axis=0)
    return labels, centers


def _fit_isolation_outliers(X_scaled: np.ndarray, contamination: float = 0.20, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    if HAS_SKLEARN:
        iso = _SklearnIsolationForest(contamination=contamination, random_state=seed)
        preds = iso.fit_predict(X_scaled)
        scores = -iso.decision_function(X_scaled)
        return preds, scores
    # Pure-NumPy Random Isolation Tree Ensemble fallback when OS policy blocks sklearn .pyd DLLs
    rng = np.random.default_rng(seed)
    n, d = X_scaled.shape
    n_trees = 100
    max_depth = int(np.ceil(np.log2(max(n, 2))))
    c_n = 2.0 * (np.log(max(n - 1, 1)) + 0.5772156649) - (2.0 * (n - 1) / max(n, 1))

    def path_len(x: np.ndarray, pts: np.ndarray, depth: int) -> float:
        if len(pts) <= 1 or depth >= max_depth:
            m = len(pts)
            return depth + (2.0 * (np.log(m - 1) + 0.5772156649) - 2.0 * (m - 1) / m if m > 1 else 0.0)
        feat = int(rng.integers(0, d))
        lo, hi = float(pts[:, feat].min()), float(pts[:, feat].max())
        if hi <= lo:
            return float(depth)
        split = float(rng.uniform(lo, hi))
        if x[feat] < split:
            return path_len(x, pts[pts[:, feat] < split], depth + 1)
        return path_len(x, pts[pts[:, feat] >= split], depth + 1)

    avg_depths = np.zeros(n, dtype=float)
    for _ in range(n_trees):
        sub_idx = rng.choice(n, size=n, replace=False)
        sub_pts = X_scaled[sub_idx]
        for i in range(n):
            avg_depths[i] += path_len(X_scaled[i], sub_pts, 0)
    avg_depths /= n_trees
    scores = np.power(2.0, -avg_depths / max(c_n, 1.0))
    thresh = np.quantile(scores, 1.0 - contamination)
    preds = np.where(scores >= thresh, -1, 1)
    return preds, scores

FLEET_SOLAR_BENCHMARK = 4.098


def _safe_num(val) -> float | None:
    if val is None or pd.isna(val):
        return None
    return float(val)


def evaluate_cohort_ml(features: pd.DataFrame) -> dict[str, dict]:
    """Run cohort-isolated IsolationForest + KMeans clustering on compatible cohorts."""
    results: dict[str, dict] = {}

    # 1. Solar Hybrid cohort (25 units)
    sh = features[features["system_type"] == "solar_hybrid"].copy()
    sh_cols = [
        "daily_dod_pct",
        "mean_battery_temp_c",
        "latest_soh_pct",
        "soh_slope_per_month",
        "mean_cell_imbalance_mv",
        "solar_yield_kwh_per_kwp_day",
        "readings_gt_rated_w",
    ]
    if len(sh) >= 5:
        X_sh = sh[sh_cols].fillna(sh[sh_cols].median()).to_numpy(dtype=float)
        X_sh_scaled = _standardize(X_sh)
        preds, scores = _fit_isolation_outliers(X_sh_scaled, contamination=0.20, seed=42)
        km_labels, km_centers = _fit_kmeans(X_sh_scaled, n_clusters=3, seed=42)
        # Label clusters by mean DoD & load
        centers = pd.DataFrame(km_centers, columns=sh_cols)
        cluster_names = {}
        for cid in range(3):
            if centers.loc[cid, "daily_dod_pct"] > 0.5:
                cluster_names[cid] = "Heavy Cycling / Undersized Storage"
            elif centers.loc[cid, "solar_yield_kwh_per_kwp_day"] < -0.5:
                cluster_names[cid] = "Low Solar Utilisation / Mode-Locked"
            else:
                cluster_names[cid] = "Balanced Solar-First Operation"

        for i, row in enumerate(sh.itertuples(index=False)):
            z = np.abs(X_sh_scaled[i])
            top_idx = np.argsort(z)[::-1][:2]
            results[row.device_id] = {
                "cohort": "solar_hybrid",
                "model": "IsolationForest(contamination=0.20) + KMeans(k=3)" if HAS_SKLEARN else "IsolationTree(100) + KMeans(k=3) [NumPy]",
                "anomaly_score": round(float(scores[i]), 3),
                "is_anomaly": bool(preds[i] == -1),
                "cluster_id": int(km_labels[i]),
                "cluster_label": cluster_names[int(km_labels[i])],
                "top_drivers": [f"{sh_cols[j]} (z={X_sh_scaled[i][j]:+.1f})" for j in top_idx],
                "limitation": "Unsupervised outlier score only; no supervised failure-date labels exist in dataset.",
            }

    # 2. Home UPS cohort (25 units)
    hu = features[features["system_type"] == "home_ups"].copy()
    hu_cols = [
        "daily_dod_pct",
        "mean_battery_temp_c",
        "battery_age_months",
        "outage_hours",
        "brownout_hours",
        "readings_gt_rated_w",
    ]
    if len(hu) >= 5:
        X_hu = hu[hu_cols].fillna(hu[hu_cols].median()).to_numpy(dtype=float)
        X_hu_scaled = _standardize(X_hu)
        preds_hu, scores_hu = _fit_isolation_outliers(X_hu_scaled, contamination=0.20, seed=42)
        km_hu_labels, km_hu_centers = _fit_kmeans(X_hu_scaled, n_clusters=3, seed=42)
        centers_hu = pd.DataFrame(km_hu_centers, columns=hu_cols)
        cnames_hu = {}
        for cid in range(3):
            if centers_hu.loc[cid, "readings_gt_rated_w"] > 0.5:
                cnames_hu[cid] = "High-Load / Overworked Inverter"
            elif centers_hu.loc[cid, "outage_hours"] > 0.5:
                cnames_hu[cid] = "Heavy Outage Duty"
            else:
                cnames_hu[cid] = "Light Residential Backup"

        for i, row in enumerate(hu.itertuples(index=False)):
            z = np.abs(X_hu_scaled[i])
            top_idx = np.argsort(z)[::-1][:2]
            results[row.device_id] = {
                "cohort": "home_ups",
                "model": "IsolationForest(contamination=0.20) + KMeans(k=3)" if HAS_SKLEARN else "IsolationTree(100) + KMeans(k=3) [NumPy]",
                "anomaly_score": round(float(scores_hu[i]), 3),
                "is_anomaly": bool(preds_hu[i] == -1),
                "cluster_id": int(km_hu_labels[i]),
                "cluster_label": cnames_hu[int(km_hu_labels[i])],
                "top_drivers": [f"{hu_cols[j]} (z={X_hu_scaled[i][j]:+.1f})" for j in top_idx],
                "limitation": "Lead-acid units lack BMS SOH/cell-voltage sensors; clustering relies on load, temperature, age, and outages.",
            }

    # 3. Grid-tie cohort (4 units — too small for ML clustering; rule-based benchmark only)
    for row in features[features["system_type"] == "grid_tie_solar"].itertuples(index=False):
        results[row.device_id] = {
            "cohort": "grid_tie_solar",
            "model": "Rule-based benchmark (n=4 too small for ML)",
            "anomaly_score": 0.0,
            "is_anomaly": False,
            "cluster_id": 0,
            "cluster_label": "Grid-Tie Solar Benchmark Cohort",
            "top_drivers": [],
            "limitation": "4 units only; no battery sensors installed.",
        }
    return results


def analyze_device_rules(row: pd.Series, hu_normal_med_temp: float, ml_info: dict) -> dict:
    """Apply transparent, calibrated engineering rules for one unit."""
    findings = []
    tags = []
    # Calibrated additive risk score (0-100, capped at 100), documented transparently
    risk_points = 0

    def add_finding(tag: str, pts: int, priority: str, observed: str, evidence: str, explanation: str, confidence: str, inspection: str, tech_req: bool, script: str):
        nonlocal risk_points
        risk_points = min(100, risk_points + pts)
        tags.append(tag)
        findings.append({
            "tag": tag,
            "priority": priority,
            "observed_behaviour": observed,
            "supporting_telemetry": evidence,
            "possible_explanation": explanation,
            "confidence": confidence,
            "recommended_inspection": inspection,
            "technician_required": tech_req,
            "customer_script": script,
        })

    did = row["device_id"]
    st = row["system_type"]
    rated_w = float(row["rated_w"])
    p95_w = _safe_num(row["p95_load_w"])
    p95_ratio = (p95_w / rated_w) if p95_w is not None else 0.0
    pv_kwp = float(row["pv_capacity_wp"]) / 1000.0
    yld = _safe_num(row["solar_yield_kwh_per_kwp_day"])

    # 1. Solar idle / settings lock
    if pv_kwp > 0 and yld is not None and yld < 0.5:
        exp_kwh = pv_kwp * FLEET_SOLAR_BENCHMARK
        act_kwh = float(row["avg_daily_pv_kwh"])
        add_finding(
            "PANELS_NOT_PRODUCING",
            45,
            "Critical",
            f"Solar generation averaged {act_kwh:.2f} kWh/day ({yld:.3f} kWh/kWp/day) vs {exp_kwh:.1f} kWh/day expected.",
            f"Midday grid draw {row['midday_grid_w']:.0f} W; peak PV during outages reached {int(row['max_pv_w'])} W.",
            "Inverter may be locked in utility_first priority, PV breaker tripped, or commissioning priority misconfigured.",
            "High",
            "Verify inverter output_priority setting, DC isolator, and solar string voltage.",
            True,
            f"Your {pv_kwp:g} kW solar panels should make ~{exp_kwh:.1f} units/day, but made only {act_kwh:.2f} units/day. We are sending a technician to check the inverter mode and connections.",
        )

    if st == "solar_hybrid" and yld is not None and yld >= 0.5 and float(row["pct_full_by_11am"]) >= 20.0 and yld < 3.0:
        exp_kwh = pv_kwp * FLEET_SOLAR_BENCHMARK
        act_kwh = float(row["avg_daily_pv_kwh"])
        add_finding(
            "SOLAR_WASTED",
            20,
            "High",
            f"Battery reaches >=98% SOC before 11:00 IST on {row['pct_full_by_11am']:.0f}% of days, capping solar yield at {yld:.2f} kWh/kWp/day.",
            f"Actual PV {act_kwh:.1f} kWh/day vs ~{exp_kwh:.1f} kWh/day benchmark; battery capacity {int(row['battery_capacity_ah'])} Ah.",
            "Battery storage is too small for the rooftop array, forcing afternoon solar curtailment.",
            "High",
            "Audit afternoon load shifting or propose stepping up battery capacity.",
            False,
            f"Your battery fills up before 11 AM on {row['pct_full_by_11am']:.0f}% of days, leaving your {pv_kwp:g} kW panels making {act_kwh:.1f} units/day instead of ~{exp_kwh:.1f}.",
        )

    # 2. LFP battery checks
    if row["battery_chemistry"] == "lfp":
        soh = float(row["latest_soh_pct"])
        slope = float(row["soh_slope_per_month"])
        imb = float(row["mean_cell_imbalance_mv"])
        max_imb = float(row["max_cell_imbalance_mv"])
        dod = float(row["daily_dod_pct"])
        e03 = int(row["fault_E03"])

        if (soh < 90.0 and slope <= -0.5) or (bool(row["battery_replaced_mid_year"]) and slope <= -0.5):
            is_crit = soh < 90.0 and slope <= -0.5
            add_finding(
                "BATTERY_AGEING_FAST",
                35 if is_crit else 25,
                "Critical" if is_crit else "High",
                f"LFP SOH at {soh:.1f}% declining at {abs(slope):.2f} points/month" + (" (post-replacement pack)." if row["battery_replaced_mid_year"] else "."),
                f"Daily DoD {dod:.1f}%, battery age {row['battery_age_months']:.1f} months, E03 shutoffs {e03}.",
                "Accelerated capacity loss possibly linked to repeated deep cycling (>70% DoD) or overload stress.",
                "High",
                "Run BMS capacity test, inspect load profile, and evaluate battery sizing upgrade.",
                True,
                f"Your battery health is {soh:.1f}% and falling {abs(slope):.2f} points/month — we should inspect it before backup duration drops further.",
            )
        if imb > 45.0:
            add_finding(
                "CELL_IMBALANCE_HIGH",
                30 if max_imb >= 110 else 20,
                "Critical" if max_imb >= 110 else "High",
                f"Mean cell imbalance {imb:.1f} mV (peak {max_imb:.0f} mV vs ~120 mV E04 trip threshold).",
                f"Current-battery E04 count: {int(row['fault_E04_current_battery'])}; full-year E04: {int(row['fault_E04'])}.",
                "Cell group divergence possibly from thermal gradient, high C-rate discharge, or BMS balancing drift.",
                "High",
                "Perform controlled top-balance charge and inspect BMS cell readings.",
                True,
                f"Your battery cells are {imb:.0f} mV out of balance (peaking at {max_imb:.0f} mV) — a technician check can prevent sudden shutdowns.",
            )
        if dod > 70.0:
            add_finding(
                "BATTERY_TOO_SMALL",
                15,
                "High" if (soh < 90.0 or abs(slope) >= 0.5 or e03 > 0) else "Medium",
                f"Mean daily Depth of Discharge is {dod:.1f}% on {int(row['battery_capacity_ah'])} Ah bank.",
                f"{e03} low-battery shutdowns (E03) recorded.",
                "Stored energy is insufficient for overnight/outage household demand.",
                "High",
                "Review critical load circuits and discuss battery expansion.",
                False,
                f"Your {int(row['battery_capacity_ah'])} Ah battery uses {dod:.0f}% of its charge every day ({e03} low-battery shutoffs).",
            )

    # 3. Lead-acid checks
    if row["battery_chemistry"] == "lead_acid":
        temp = float(row["mean_battery_temp_c"])
        age = float(row["battery_age_months"])
        if temp >= 29.4:
            add_finding(
                "BATTERY_RUNNING_HOT",
                25,
                "High",
                f"Annual mean battery temperature {temp:.1f} °C (+{temp - hu_normal_med_temp:.1f} °C above normal peers).",
                f"Comparable normal-load Home UPS median is {hu_normal_med_temp:.1f} °C.",
                "Elevated heat possibly caused by continuous heavy inverter load, poor enclosure airflow, or float overcharge.",
                "Medium",
                "Check enclosure ventilation, electrolyte level, and charging voltage.",
                True,
                f"Your battery averaged {temp:.1f} °C, about {temp - hu_normal_med_temp:.1f} °C hotter than similar homes — checking ventilation and load will protect battery life.",
            )
        if age >= 36.0:
            stressed = p95_ratio >= 0.80 or float(row["daily_dod_pct"]) >= 10.0 or float(row["outage_hours"]) >= 100.0
            add_finding(
                "BATTERY_OLD",
                18 if stressed else 10,
                "High" if stressed else "Medium",
                f"Lead-acid battery is {age:.1f} months old (typical life ~42 months).",
                f"Outages {row['outage_hours']:.1f} h/yr, daily DoD {row['daily_dod_pct']:.1f}%.",
                "Approaching end of typical tubular lead-acid service life; plates may be sulphating.",
                "Medium",
                "Perform specific gravity / load-bank test and top up distilled water.",
                True,
                f"Your battery is {age:.0f} months old (typical life ~42 months) — let us check water level and backup health before peak outage season.",
            )

    # 4. Inverter overload (reports_faults + silent units)
    if p95_w is not None:
        e01 = _safe_num(row["fault_E01"])
        gt_rated = int(row["readings_gt_rated_w"])
        if (e01 is not None and e01 >= 100) or gt_rated >= 100 or p95_ratio >= 0.80:
            severe = (e01 is not None and e01 >= 1000) or gt_rated >= 1000 or p95_ratio >= 0.85
            add_finding(
                "OVERLOADED_INVERTER",
                40 if severe else 25,
                "Critical" if severe else "High",
                f"Load exceeded {int(rated_w)} W limit {gt_rated:,} times (95th-percentile {p95_w:.0f} W, max {int(row['max_load_w'])} W).",
                f"Fault reporting: {'E01=' + str(int(e01)) if row['reports_faults'] else 'Silent model (inferred from raw watts)'}.",
                "Heavy appliances (AC, geyser, water pump, or workshop machinery) connected to backup output.",
                "High",
                "Audit connected backup circuits; move heavy loads to raw mains or upgrade inverter VA.",
                True,
                f"Your inverter crossed its {int(rated_w):,} W limit {gt_rated:,} times (peaking at {int(row['max_load_w']):,} W) — shifting heavy appliances off backup prevents trips.",
            )

    # 5. Mains quality
    e05 = _safe_num(row["fault_E05"])
    bo_hrs = float(row["brownout_hours"])
    if (e05 is not None and e05 >= 100) or bo_hrs >= 10.0:
        add_finding(
            "POOR_MAINS_SUPPLY",
            10,
            "Medium",
            f"Mains voltage dropped between 50–180 V for {bo_hrs:.1f} hours/yr across {row['outage_hours']:.1f} outage hours.",
            f"E05 alerts: {int(e05) if e05 is not None else 'Not reported (inferred from grid_voltage_v)'}.",
            "Feeder-level voltage instability in area.",
            "High",
            "Recommend external voltage stabiliser or surge protection.",
            False,
            f"Your area saw {bo_hrs:.1f} hours of weak mains voltage and {row['outage_hours']:.0f} outage hours — a voltage stabiliser will protect appliances.",
        )

    # Overall priority from calibrated risk_points
    if risk_points >= 40 or any(f["priority"] == "Critical" for f in findings):
        overall_priority = "Critical"
    elif risk_points >= 20 or any(f["priority"] == "High" for f in findings):
        overall_priority = "High"
    elif risk_points >= 10 or findings:
        overall_priority = "Medium"
    else:
        overall_priority = "Low"

    return {
        "device_id": did,
        "system_type": st,
        "sku": row["sku"],
        "area": row["area"],
        "priority": overall_priority,
        "risk_score": risk_points,
        "risk_formula": "Additive rule score (0-100): Idle solar +45, Critical/High overload +40/+25, Fast LFP ageing +35/+25, Cell imbalance +30/+20, Hot lead-acid +25, Solar wasted +20, Old lead-acid +18/+10, Small battery +15, Poor mains +10.",
        "tags": tags,
        "findings": findings,
        "ml_context": ml_info,
        "technician_required": any(f["technician_required"] for f in findings),
        "recommended_action": findings[0]["recommended_inspection"] if findings else "No action required; routine annual check only.",
    }
