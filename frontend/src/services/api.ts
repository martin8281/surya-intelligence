import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
  timeout: 20000,
});

export interface OverviewResponse {
  kpis: {
    total_connected_devices: number;
    devices_reporting_recently: number;
    devices_requiring_attention: number;
    high_risk_devices: number;
    average_lfp_soh_pct: number;
    total_measured_pv_kwh: number;
    total_measured_load_kwh: number;
    total_grid_import_kwh: number;
    total_grid_export_kwh: number;
    fault_event_count_current_batteries: number;
    data_quality_clean_rows: number;
    data_quality_fixes: number;
  };
  distributions: {
    priority: Record<string, number>;
    system_type: Record<string, number>;
    gateway_fw: Record<string, number>;
    fault_codes: Record<string, number>;
    area_counts: Record<string, number>;
  };
  priority_alerts: Array<{
    device_id: string;
    area: string;
    sku: string;
    system_type: string;
    priority: string;
    risk_score: number;
    main_issue: string;
    supporting_evidence: string;
    recommended_action: string;
  }>;
  key_insights: string[];
  provenance: string;
}

export interface DeviceSummary {
  device_id: string;
  system_type: string;
  model: string;
  sku: string;
  area: string;
  area_type: string;
  gateway_fw: string;
  battery_chemistry: string;
  battery_capacity_ah: number | null;
  pv_capacity_wp: number;
  rated_w: number;
  true_battery_age_months: number | null;
  battery_replaced_mid_year: boolean;
  priority: string;
  risk_score: number;
  tags: string[];
  outage_hours: number;
  latest_soh_pct: number | null;
  solar_yield_kwh_per_kwp_day: number | null;
}
