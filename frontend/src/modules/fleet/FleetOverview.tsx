import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Calculator } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, OverviewResponse } from "../../services/api";
import { AdvisorDrawer } from "../../components/AdvisorDrawer";
import {
  Card,
  KpiCard,
  PageHeader,
  PriorityPill,
  ProvenanceBadge,
  StatusState,
  WhyAccordion,
} from "../../components/ui";
import { formatNum, systemTypeLabel } from "../../utils/format";

const PIE_COLORS = ["#2563EB", "#0D9488", "#F59E0B", "#DC2626", "#16A34A"];

export function FleetOverview({ dateRange }: { dateRange: string }) {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [monthly, setMonthly] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [advisorOpen, setAdvisorOpen] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    setLoading(true);
    const startMonth = dateRange === "3m" ? "2026-02" : dateRange === "6m" ? "2025-11" : "";
    Promise.all([
      api.get<OverviewResponse>("/overview"),
      api.get<{ monthly: Array<Record<string, unknown>> }>(
        `/overview/trends${startMonth ? `?start_month=${startMonth}` : ""}`
      ),
    ])
      .then(([ov, tr]) => {
        setData(ov.data);
        setMonthly(tr.data.monthly);
        setError(null);
      })
      .catch((err) => setError(err?.message || "Failed to load fleet overview"))
      .finally(() => setLoading(false));
  }, [dateRange]);

  const sysData = data
    ? Object.entries(data.distributions.system_type).map(([name, value]) => ({
        name: systemTypeLabel(name),
        value,
      }))
    : [];
  const fwData = data
    ? Object.entries(data.distributions.gateway_fw).map(([name, value]) => ({
        name: `FW ${name}`,
        value,
      }))
    : [];
  const faultData = data
    ? Object.entries(data.distributions.fault_codes).map(([name, value]) => ({
        name,
        count: value,
      }))
    : [];
  const areaData = data
    ? Object.entries(data.distributions.area_counts)
        .map(([area, count]) => ({ area, count }))
        .sort((a, b) => b.count - a.count)
    : [];

  return (
    <div>
      <PageHeader
        title="Fleet Overview"
        description="Clean executive snapshot of the 54 connected Suryavolt units across Bengaluru (May 2025 – Apr 2026)."
        right={
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={() => setAdvisorOpen(true)}
              className="inline-flex items-center gap-2 rounded-xl bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-blue-700"
            >
              <Calculator className="h-4 w-4" /> Smart Buying Advisor
            </button>
            {data ? <ProvenanceBadge type="measured" /> : null}
          </div>
        }
      />

      <AdvisorDrawer open={advisorOpen} onClose={() => setAdvisorOpen(false)} />

      <StatusState loading={loading} error={error} empty={!data}>
        {data && (
          <div className="space-y-8">
            {/* 4 Spacious Primary KPI Cards */}
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
              <KpiCard
                label="Total Connected Devices"
                value={data.kpis.total_connected_devices}
                sub="25 Home UPS · 25 Hybrid · 4 Grid-Tie"
                badge="measured"
              />
              <KpiCard
                label="Requiring Attention"
                value={data.kpis.devices_requiring_attention}
                sub="Critical, High, or Medium priority"
                tone="warn"
                badge="calculated"
              />
              <KpiCard
                label="High-Risk (Critical)"
                value={data.kpis.high_risk_devices}
                sub="Needs immediate service review"
                tone="critical"
                badge="calculated"
              />
              <KpiCard
                label="Avg LFP Battery SOH"
                value={`${data.kpis.average_lfp_soh_pct}%`}
                sub="25 Solar Hybrids (Lead-acid excluded)"
                tone="blue"
                badge="measured"
              />
            </div>

            {/* Energy Source Breakdown KPI Cards: From Wall vs From Roof */}
            <div>
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-bold text-[#14213D]">
                    Where Did the Fleet&apos;s Energy Come From? (May 2025 – Apr 2026)
                  </h2>
                  <p className="text-xs text-[#64748B]">
                    Measured 5-minute energy totals pulled from the wall (grid), generated on the roof (solar), delivered to home circuits, and exported back.
                  </p>
                </div>
                <ProvenanceBadge type="calculated" />
              </div>
              <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
                <KpiCard
                  label="Energy Taken from Wall (Grid)"
                  value={`${formatNum(data.kpis.total_grid_import_kwh, 0)} kWh`}
                  sub="Pulled from BESCOM mains across 54 units"
                  tone="blue"
                  badge="calculated"
                />
                <KpiCard
                  label="Energy Taken from Roof (Solar)"
                  value={`${formatNum(data.kpis.total_measured_pv_kwh, 0)} kWh`}
                  sub="Generated by 29 rooftop solar units"
                  tone="teal"
                  badge="calculated"
                />
                <KpiCard
                  label="Energy Used by Home Circuits"
                  value={`${formatNum(data.kpis.total_measured_load_kwh, 0)} kWh`}
                  sub="50 UPS/Hybrid units (4 Grid-Tie exclude house load)"
                  badge="calculated"
                />
                <KpiCard
                  label="Energy Sent Back to Grid"
                  value={`${formatNum(data.kpis.total_grid_export_kwh, 0)} kWh`}
                  sub="Net surplus exported (mainly 4 Grid-Tie units)"
                  tone="success"
                  badge="calculated"
                />
              </div>
            </div>

            {/* Expandable Technical KPIs & Key Operational Insights */}
            <WhyAccordion
              question="Why are these units flagged? View technical metrics & key fleet insights"
              accent="blue"
            >
              <div className="space-y-5">
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <KpiCard
                    label="Reporting Through Period"
                    value={data.kpis.devices_reporting_recently}
                    sub="42 FW 2.x + 12 Legacy FW 1.x"
                    tone="teal"
                    badge="measured"
                  />
                  <KpiCard
                    label="Total Measured PV Energy"
                    value={`${formatNum(data.kpis.total_measured_pv_kwh, 0)} kWh`}
                    sub="29 solar units (5-min integrated)"
                    tone="teal"
                    badge="calculated"
                  />
                  <KpiCard
                    label="Current-Pack Fault Readings"
                    value={formatNum(data.kpis.fault_event_count_current_batteries, 0)}
                    sub="Excludes pre-swap E04 on replaced packs"
                    badge="measured"
                  />
                  <KpiCard
                    label="Data-Quality Clean Rows"
                    value={formatNum(data.kpis.data_quality_clean_rows, 0)}
                    sub={`${formatNum(data.kpis.data_quality_fixes, 0)} anomalies cleaned/blanked`}
                    tone="success"
                    badge="calculated"
                  />
                </div>

                <div>
                  <div className="mb-2.5 flex items-center justify-between">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-[#64748B]">
                      Operational Key Insights
                    </h3>
                    <ProvenanceBadge type="calculated" />
                  </div>
                  <ul className="grid gap-3 text-sm leading-relaxed text-[#14213D] sm:grid-cols-2">
                    {data.key_insights.map((ins, i) => (
                      <li
                        key={i}
                        className="rounded-xl border border-[#E5EAF1] bg-white p-4 shadow-sm"
                      >
                        {ins}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </WhyAccordion>

            {/* Primary Charts */}
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <Card>
                <div className="mb-4 flex items-center justify-between">
                  <h3 className="text-sm font-bold text-[#14213D]">
                    Monthly Fleet Energy &amp; LFP SOH Trend
                  </h3>
                  <ProvenanceBadge type="measured" />
                </div>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={monthly}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                      <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#64748B" }} />
                      <YAxis yAxisId="left" tick={{ fontSize: 11, fill: "#64748B" }} />
                      <YAxis
                        yAxisId="right"
                        orientation="right"
                        domain={[85, 100]}
                        tick={{ fontSize: 11, fill: "#0D9488" }}
                      />
                      <Tooltip />
                      <Legend />
                      <Line
                        yAxisId="left"
                        type="monotone"
                        dataKey="total_pv_kwh"
                        name="Solar PV (kWh)"
                        stroke="#0D9488"
                        strokeWidth={2.2}
                      />
                      <Line
                        yAxisId="left"
                        type="monotone"
                        dataKey="total_load_kwh"
                        name="Backup Load (kWh)"
                        stroke="#2563EB"
                        strokeWidth={2.2}
                      />
                      <Line
                        yAxisId="right"
                        type="monotone"
                        dataKey="avg_lfp_soh"
                        name="Avg LFP SOH (%)"
                        stroke="#F59E0B"
                        strokeWidth={2}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card>
                <div className="mb-4 flex items-center justify-between">
                  <h3 className="text-sm font-bold text-[#14213D]">
                    Fault Code Distribution (All Reporting Units)
                  </h3>
                  <ProvenanceBadge type="measured" />
                </div>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={faultData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                      <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#64748B" }} />
                      <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                      <Tooltip />
                      <Bar
                        dataKey="count"
                        name="Fault Readings"
                        fill="#2563EB"
                        radius={[6, 6, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>

            {/* Expandable Breakdown Charts */}
            <WhyAccordion
              question="Where are units located & what hardware mix do they run?"
              accent="teal"
            >
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
                <Card>
                  <h3 className="mb-3 text-sm font-bold text-[#14213D]">Device Type Mix</h3>
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={sysData} dataKey="value" nameKey="name" outerRadius={72} label>
                          {sysData.map((_, i) => (
                            <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <Card>
                  <h3 className="mb-3 text-sm font-bold text-[#14213D]">
                    Gateway Firmware Distribution
                  </h3>
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={fwData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                        <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#64748B" }} />
                        <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                        <Tooltip />
                        <Bar dataKey="value" name="Units" fill="#0D9488" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <Card>
                  <h3 className="mb-3 text-sm font-bold text-[#14213D]">Area-wise Device Count</h3>
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={areaData} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                        <XAxis type="number" tick={{ fontSize: 10, fill: "#64748B" }} />
                        <YAxis
                          dataKey="area"
                          type="category"
                          width={115}
                          tick={{ fontSize: 10, fill: "#64748B" }}
                        />
                        <Tooltip />
                        <Bar dataKey="count" name="Units" fill="#2563EB" radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              </div>
            </WhyAccordion>

            {/* Priority Alerts with expandable "Why is this happening?" */}
            <Card>
              <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-base font-bold text-[#14213D]">Top Priority Fleet Alerts</h3>
                  <p className="mt-0.5 text-xs text-[#64748B]">
                    Expand any unit below to see why it was flagged and the recommended next action.
                  </p>
                </div>
                <button
                  onClick={() => navigate("/service")}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#E5EAF1] bg-[#F7F9FC] px-3.5 py-2 text-xs font-semibold text-[#2563EB] transition hover:border-[#2563EB] hover:bg-blue-50"
                >
                  Open Service Center <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>

              <div className="space-y-3">
                {data.priority_alerts.map((a) => (
                  <div
                    key={a.device_id}
                    className="rounded-xl border border-[#E5EAF1] bg-[#F7F9FC]/60 p-4 transition-all duration-200 hover:border-blue-200 hover:bg-white hover:shadow-sm"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-3">
                        <button
                          onClick={() => navigate(`/battery?device=${a.device_id}`)}
                          className="text-sm font-bold text-[#2563EB] hover:underline"
                        >
                          {a.device_id}
                        </button>
                        <span className="text-xs font-medium text-[#64748B]">
                          {a.area} · {a.sku}
                        </span>
                        <PriorityPill priority={a.priority} />
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-sm font-semibold text-[#14213D]">{a.main_issue}</span>
                        <button
                          onClick={() => navigate(`/battery?device=${a.device_id}`)}
                          className="rounded-lg border border-[#E5EAF1] bg-white px-2.5 py-1 text-xs font-semibold text-[#14213D] transition hover:border-[#2563EB] hover:text-[#2563EB]"
                        >
                          Inspect
                        </button>
                      </div>
                    </div>

                    <div className="mt-3">
                      <WhyAccordion question="Why is this happening & what should we do?" accent="amber">
                        <div className="grid gap-3 sm:grid-cols-2">
                          <div>
                            <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                              Supporting Telemetry Evidence
                            </div>
                            <p className="mt-1 text-xs leading-relaxed text-[#14213D]">
                              {a.supporting_evidence}
                            </p>
                          </div>
                          <div>
                            <div className="text-[11px] font-bold uppercase tracking-wider text-[#0D9488]">
                              Recommended Action
                            </div>
                            <p className="mt-1 text-xs leading-relaxed text-[#14213D]">
                              {a.recommended_action}
                            </p>
                          </div>
                        </div>
                      </WhyAccordion>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        )}
      </StatusState>
    </div>
  );
}
