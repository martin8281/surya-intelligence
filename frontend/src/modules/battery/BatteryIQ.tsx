import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, DeviceSummary } from "../../services/api";
import {
  Card,
  KpiCard,
  PageHeader,
  PriorityPill,
  ProvenanceBadge,
  StatusState,
  WhyAccordion,
} from "../../components/ui";
import { systemTypeLabel } from "../../utils/format";

export function BatteryIQ({ dateRange }: { dateRange: string }) {
  const [params, setParams] = useSearchParams();
  const [devices, setDevices] = useState<DeviceSummary[]>([]);
  const [selectedId, setSelectedId] = useState(params.get("device") || "SV-0004");
  const [detail, setDetail] = useState<Record<string, any> | null>(null);
  const [trends, setTrends] = useState<Array<Record<string, any>>>([]);
  const [faults, setFaults] = useState<Record<string, any> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<{ devices: DeviceSummary[] }>("/devices")
      .then((r) => setDevices(r.data.devices))
      .catch(() => {});
  }, []);

  useEffect(() => {
    const q = params.get("device");
    if (q && q !== selectedId) setSelectedId(q);
  }, [params]);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    const start = dateRange === "3m" ? "2026-02-01" : dateRange === "6m" ? "2025-11-01" : "";
    Promise.all([
      api.get(`/battery/${selectedId}`),
      api.get(`/battery/${selectedId}/trends${start ? `?start_date=${start}` : ""}`),
      api.get(`/battery/${selectedId}/faults`),
    ])
      .then(([b, t, f]) => {
        setDetail(b.data);
        setTrends(t.data.trends);
        setFaults(f.data);
        setError(null);
      })
      .catch((err) => setError(err?.message || "Failed to load Battery IQ"))
      .finally(() => setLoading(false));
  }, [selectedId, dateRange]);

  const m = detail?.metrics;
  const assess = detail?.assessment;

  return (
    <div>
      <PageHeader
        title="Battery IQ"
        description="Engineering rules, cohort-isolated ML outlier detection, and BMS/temperature trends."
        right={
          <select
            value={selectedId}
            onChange={(e) => {
              setSelectedId(e.target.value);
              setParams({ device: e.target.value });
            }}
            className="rounded-xl border border-[#E5EAF1] bg-white px-4 py-2.5 text-sm font-semibold text-[#14213D] shadow-sm transition focus:border-[#2563EB] focus:outline-none"
          >
            {devices.map((d) => (
              <option key={d.device_id} value={d.device_id}>
                {d.device_id} · {d.sku} ({d.area})
              </option>
            ))}
          </select>
        }
      />

      <StatusState loading={loading} error={error} empty={!detail}>
        {detail && m && assess && (
          <div className="space-y-8">
            {/* Field Guide smoothly collapsed behind a friendly question */}
            {detail.field_guide && (
              <WhyAccordion
                question="What do battery SOH, DoD, cell imbalance & fault codes mean? (Plain-English Guide)"
                accent="teal"
              >
                <div className="grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-3">
                  {Object.entries(detail.field_guide).map(([k, v]) => (
                    <div
                      key={k}
                      className="rounded-xl border border-[#E5EAF1] bg-white p-3.5 shadow-sm"
                    >
                      <div className="font-bold uppercase tracking-wide text-[#0D9488]">
                        {k.replace("_", " ")}
                      </div>
                      <p className="mt-1.5 leading-relaxed text-[#64748B]">{String(v)}</p>
                    </div>
                  ))}
                </div>
              </WhyAccordion>
            )}

            {/* Device Info Banner */}
            <Card className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="flex flex-wrap items-center gap-3">
                  <span className="text-xl font-bold text-[#14213D]">{detail.device_id}</span>
                  <PriorityPill priority={assess.priority} />
                  <span className="rounded-lg bg-[#F7F9FC] px-2.5 py-1 text-xs font-medium text-[#64748B]">
                    {systemTypeLabel(detail.system_type)} · {detail.sku}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-[#64748B]">
                  Area: <strong className="text-[#14213D]">{detail.area}</strong> · Gateway FW{" "}
                  <strong className="text-[#14213D]">{detail.gateway_fw}</strong> · Rated{" "}
                  <strong className="text-[#14213D]">{detail.rated_w} W</strong>
                  {m.battery_replaced_mid_year ? (
                    <span className="ml-2 rounded-md bg-amber-50 px-2 py-0.5 font-semibold text-amber-800">
                      Battery swapped mid-year on {m.detected_replacement_date}
                    </span>
                  ) : null}
                </p>
              </div>
              <div className="text-right text-xs">
                <ProvenanceBadge type="predicted" />
                <div className="mt-1.5 font-semibold text-[#14213D]">
                  {assess.ml_context.cluster_label}
                </div>
                <div className="mt-0.5 text-[#64748B]">
                  Outlier score: {assess.ml_context.anomaly_score} (
                  {assess.ml_context.is_anomaly ? "Anomaly" : "Normal cohort"})
                </div>
              </div>
            </Card>

            {/* Core Battery KPIs */}
            {detail.system_type === "grid_tie_solar" ? (
              <Card className="bg-[#F7F9FC] text-sm leading-relaxed text-[#64748B]">
                Grid-Tie Solar units have <strong className="text-[#14213D]">no battery bank</strong>.
                Battery health, DoD, temperature, and cell-imbalance metrics are not applicable.
              </Card>
            ) : (
              <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
                <KpiCard
                  label="Latest Battery SOH"
                  value={m.latest_soh_pct !== null ? `${m.latest_soh_pct}%` : "Not supported"}
                  sub={
                    m.soh_slope_per_month !== null
                      ? `Slope: ${m.soh_slope_per_month} pts/mo`
                      : "Lead-acid lacks BMS SOH"
                  }
                  tone={m.latest_soh_pct !== null && m.latest_soh_pct < 90 ? "critical" : "teal"}
                  badge="measured"
                />
                <KpiCard
                  label="Daily DoD"
                  value={m.daily_dod_pct !== null ? `${m.daily_dod_pct}%` : "—"}
                  sub={`Bank: ${m.battery_capacity_ah || "—"} Ah`}
                  badge="calculated"
                />
                <KpiCard
                  label="Mean Battery Temp"
                  value={m.mean_battery_temp_c !== null ? `${m.mean_battery_temp_c} °C` : "—"}
                  sub={`True age: ${m.battery_age_months} months`}
                  tone={m.mean_battery_temp_c >= 29.4 ? "warn" : "default"}
                  badge="measured"
                />
                <KpiCard
                  label="Mean Cell Imbalance"
                  value={
                    m.mean_cell_imbalance_mv !== null
                      ? `${m.mean_cell_imbalance_mv} mV`
                      : "Not supported"
                  }
                  sub={
                    faults?.summary?.E04_full_year
                      ? `Full-yr E04: ${faults.summary.E04_full_year} (Current: ${faults.summary.E04_current_battery})`
                      : `Cycles: ${m.latest_cycle_count ?? "—"}`
                  }
                  badge="measured"
                />
              </div>
            )}

            {/* Engineering Analysis with Down-Arrow Why Explanations */}
            <Card>
              <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-base font-bold text-[#14213D]">Engineering &amp; ML Diagnosis</h3>
                  <p className="mt-0.5 text-xs text-[#64748B]">
                    Open any finding below to read the root-cause explanation and field checklist.
                  </p>
                </div>
                <span className="rounded-lg bg-[#F7F9FC] px-3 py-1.5 text-xs font-semibold text-[#14213D]">
                  Risk Score: {assess.risk_score}/100
                </span>
              </div>

              {assess.findings.length === 0 ? (
                <p className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 text-sm text-[#16A34A]">
                  No abnormal battery or inverter conditions flagged for this unit.
                </p>
              ) : (
                <div className="space-y-4">
                  {assess.findings.map((f: any, idx: number) => (
                    <div
                      key={idx}
                      className="rounded-xl border border-[#E5EAF1] bg-[#F7F9FC]/60 p-5 transition-all duration-200 hover:bg-white hover:shadow-sm"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-sm font-bold text-[#14213D]">{f.tag}</span>
                        <div className="flex flex-wrap items-center gap-2">
                          <PriorityPill priority={f.priority} />
                          <span className="rounded-lg border border-[#E5EAF1] bg-white px-2.5 py-0.5 text-xs font-medium text-[#64748B]">
                            Confidence: {f.confidence} · Tech Visit:{" "}
                            {f.technician_required ? "Yes" : "Optional"}
                          </span>
                        </div>
                      </div>
                      <p className="mt-2.5 text-sm text-[#14213D]">{f.observed_behaviour}</p>

                      <div className="mt-3.5">
                        <WhyAccordion
                          question="Why is this happening & what should we inspect?"
                          defaultOpen={idx === 0}
                          accent="blue"
                        >
                          <div className="grid gap-4 text-xs leading-relaxed sm:grid-cols-2">
                            <div>
                              <div className="font-bold uppercase tracking-wider text-[#64748B]">
                                Supporting Telemetry
                              </div>
                              <p className="mt-1 text-[#14213D]">{f.supporting_telemetry}</p>
                            </div>
                            <div>
                              <div className="font-bold uppercase tracking-wider text-[#2563EB]">
                                Why Might This Be Happening?
                              </div>
                              <p className="mt-1 text-[#14213D]">{f.possible_explanation}</p>
                            </div>
                            <div className="sm:col-span-2">
                              <div className="font-bold uppercase tracking-wider text-[#0D9488]">
                                Recommended Inspection
                              </div>
                              <p className="mt-1 text-[#14213D]">{f.recommended_inspection}</p>
                            </div>
                          </div>
                        </WhyAccordion>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <div className="mt-5">
                <WhyAccordion question="Why did the ML cohort model assign this outlier score?" accent="slate">
                  <div className="space-y-2 text-xs leading-relaxed text-[#64748B]">
                    <p>
                      <strong className="text-[#14213D]">Cluster:</strong>{" "}
                      {assess.ml_context.cluster_label} (Score: {assess.ml_context.anomaly_score})
                    </p>
                    {Array.isArray(assess.ml_context.top_drivers) &&
                      assess.ml_context.top_drivers.length > 0 && (
                        <p>
                          <strong className="text-[#14213D]">Top cohort drivers:</strong>{" "}
                          {assess.ml_context.top_drivers.join(" · ")}
                        </p>
                      )}
                    <p>
                      <strong className="text-[#14213D]">Model limitation:</strong>{" "}
                      {assess.ml_context.limitation} Exact failure dates are not predicted without
                      labeled failure timestamps.
                    </p>
                  </div>
                </WhyAccordion>
              </div>
            </Card>

            {/* Charts */}
            {detail.system_type !== "grid_tie_solar" && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                {m.latest_soh_pct !== null && (
                  <Card>
                    <h3 className="mb-3 text-sm font-bold text-[#14213D]">
                      SOH &amp; Cell Imbalance Trend
                    </h3>
                    <div className="h-72">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={trends}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                          <XAxis dataKey="date" tick={{ fontSize: 10, fill: "#64748B" }} />
                          <YAxis
                            yAxisId="left"
                            domain={[80, 100]}
                            tick={{ fontSize: 10, fill: "#0D9488" }}
                          />
                          <YAxis
                            yAxisId="right"
                            orientation="right"
                            tick={{ fontSize: 10, fill: "#F59E0B" }}
                          />
                          <Tooltip />
                          <Legend />
                          <Line
                            yAxisId="left"
                            type="monotone"
                            dataKey="latest_soh_pct"
                            name="SOH (%)"
                            stroke="#0D9488"
                            strokeWidth={2}
                            dot={false}
                          />
                          <Line
                            yAxisId="right"
                            type="monotone"
                            dataKey="mean_imb_mv"
                            name="Cell Imbalance (mV)"
                            stroke="#F59E0B"
                            strokeWidth={2}
                            dot={false}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>
                )}

                <Card>
                  <h3 className="mb-3 text-sm font-bold text-[#14213D]">
                    Daily SOC Swing &amp; Battery Temperature
                  </h3>
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={trends}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                        <XAxis dataKey="date" tick={{ fontSize: 10, fill: "#64748B" }} />
                        <YAxis
                          yAxisId="left"
                          domain={[0, 100]}
                          tick={{ fontSize: 10, fill: "#2563EB" }}
                        />
                        <YAxis
                          yAxisId="right"
                          orientation="right"
                          domain={[15, 45]}
                          tick={{ fontSize: 10, fill: "#DC2626" }}
                        />
                        <Tooltip />
                        <Legend />
                        <Line
                          yAxisId="left"
                          type="monotone"
                          dataKey="dod_pct"
                          name="Daily DoD (%)"
                          stroke="#2563EB"
                          strokeWidth={2}
                          dot={false}
                        />
                        <Line
                          yAxisId="right"
                          type="monotone"
                          dataKey="mean_temp_c"
                          name="Mean Temp (°C)"
                          stroke="#DC2626"
                          strokeWidth={2}
                          dot={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              </div>
            )}
          </div>
        )}
      </StatusState>
    </div>
  );
}
