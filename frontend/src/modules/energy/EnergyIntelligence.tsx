import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowRight, Battery, Home, Sun, UtilityPole } from "lucide-react";
import { api, DeviceSummary } from "../../services/api";
import {
  Card,
  PageHeader,
  ProvenanceBadge,
  StatusState,
  WhyAccordion,
} from "../../components/ui";
import { systemTypeLabel } from "../../utils/format";

export function EnergyIntelligence() {
  const [devices, setDevices] = useState<DeviceSummary[]>([]);
  const [selectedId, setSelectedId] = useState("SV-0002");
  const [energyData, setEnergyData] = useState<Record<string, any> | null>(null);
  const [complaint, setComplaint] = useState("");
  const [investigation, setInvestigation] = useState<Record<string, any> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<{ devices: DeviceSummary[] }>("/devices")
      .then((r) => setDevices(r.data.devices))
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setInvestigation(null);
    api
      .get(`/energy/${selectedId}`)
      .then((r) => {
        setEnergyData(r.data);
        if (r.data.complaint_categories?.length) setComplaint(r.data.complaint_categories[0]);
        setError(null);
      })
      .catch((err) => setError(err?.message || "Failed to load energy intelligence"))
      .finally(() => setLoading(false));
  }, [selectedId]);

  async function runInvestigation() {
    if (!complaint) return;
    const res = await api.post(`/energy/${selectedId}/complaint`, { complaint });
    setInvestigation(res.data);
  }

  const flows = energyData?.flows?.daily_flows_kwh;
  const st = energyData?.system_type;

  return (
    <div>
      <PageHeader
        title="Energy Intelligence"
        description="Device-aware energy flow visualisation, 24-hour IST profiles, and customer complaint investigation."
        right={
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="rounded-xl border border-[#E5EAF1] bg-white px-4 py-2.5 text-sm font-semibold text-[#14213D] shadow-sm transition focus:border-[#2563EB] focus:outline-none"
          >
            {devices.map((d) => (
              <option key={d.device_id} value={d.device_id}>
                {d.device_id} · {systemTypeLabel(d.system_type)} ({d.area})
              </option>
            ))}
          </select>
        }
      />

      <StatusState loading={loading} error={error} empty={!energyData}>
        {energyData && flows && (
          <div className="space-y-8">
            {/* Interactive Device-Aware Flow Diagram */}
            <Card>
              <div className="mb-5 flex items-center justify-between">
                <div>
                  <h3 className="text-base font-bold text-[#14213D]">
                    Daily Average Energy Flows ({systemTypeLabel(st)} · kWh/day)
                  </h3>
                  <p className="mt-0.5 text-xs text-[#64748B]">
                    Unsupported hardware paths for this product type are dimmed automatically.
                  </p>
                </div>
                <ProvenanceBadge type="calculated" />
              </div>

              <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
                <div
                  className={`rounded-2xl border p-5 transition ${
                    st === "home_ups"
                      ? "border-dashed border-slate-200 bg-slate-50 opacity-55"
                      : "border-teal-200 bg-teal-50/40"
                  }`}
                >
                  <div className="flex items-center gap-2 text-xs font-bold text-[#0D9488]">
                    <Sun className="h-4 w-4" /> From Roof (Solar Panels)
                  </div>
                  <div className="mt-3 text-2xl font-bold text-[#14213D]">
                    {flows.solar_generated !== null
                      ? `${flows.solar_generated} kWh/d`
                      : "Not supported"}
                  </div>
                </div>

                <div className="rounded-2xl border border-blue-200 bg-blue-50/40 p-5">
                  <div className="flex items-center gap-2 text-xs font-bold text-[#2563EB]">
                    <UtilityPole className="h-4 w-4" /> From Wall (Grid Mains)
                  </div>
                  <div className="mt-3 text-2xl font-bold text-[#14213D]">
                    {flows.grid_import} kWh/d
                  </div>
                  <div className="mt-1 text-xs text-[#64748B]">
                    Sent back to grid: {flows.grid_export} kWh/d
                  </div>
                </div>

                <div
                  className={`rounded-2xl border p-5 transition ${
                    st === "grid_tie_solar"
                      ? "border-dashed border-slate-200 bg-slate-50 opacity-55"
                      : "border-amber-200 bg-amber-50/40"
                  }`}
                >
                  <div className="flex items-center gap-2 text-xs font-bold text-amber-700">
                    <Battery className="h-4 w-4" /> Battery Bank (Stored / Used)
                  </div>
                  <div className="mt-3 text-base font-bold text-[#14213D]">
                    {flows.battery_charge !== null
                      ? `Chg ${flows.battery_charge} / Dis ${flows.battery_discharge} kWh/d`
                      : "No battery"}
                  </div>
                </div>

                <div
                  className={`rounded-2xl border p-5 transition ${
                    st === "grid_tie_solar"
                      ? "border-dashed border-slate-200 bg-slate-50 opacity-55"
                      : "border-[#E5EAF1] bg-[#F7F9FC]"
                  }`}
                >
                  <div className="flex items-center gap-2 text-xs font-bold text-[#14213D]">
                    <Home className="h-4 w-4" /> To Home (Connected Load)
                  </div>
                  <div className="mt-3 text-2xl font-bold text-[#14213D]">
                    {flows.home_backup_load !== null
                      ? `${flows.home_backup_load} kWh/d`
                      : "Not measured"}
                  </div>
                </div>
              </div>

              <div className="mt-5">
                <WhyAccordion question="Why do these energy paths look like this?" accent="teal">
                  <div className="space-y-3">
                    <div className="flex flex-wrap gap-2 text-xs text-[#64748B]">
                      {energyData.flows.supported_paths.map((p: string, i: number) => (
                        <span
                          key={i}
                          className="inline-flex items-center gap-1 rounded-full border border-[#E5EAF1] bg-white px-3 py-1 font-medium text-[#14213D]"
                        >
                          <ArrowRight className="h-3 w-3 text-[#0D9488]" /> {p}
                        </span>
                      ))}
                    </div>
                    <p className="text-xs leading-relaxed text-[#64748B]">{energyData.flows.note}</p>
                  </div>
                </WhyAccordion>
              </div>
            </Card>

            {/* 24-Hour IST Profile */}
            <Card>
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-base font-bold text-[#14213D]">
                  Average 24-Hour IST Power Profile (W)
                </h3>
                <ProvenanceBadge type="measured" />
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={energyData.hourly_profile}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                    <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#64748B" }} />
                    <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                    <Tooltip />
                    <Legend />
                    {st !== "home_ups" && (
                      <Area
                        type="monotone"
                        dataKey="avg_pv_w"
                        name="Solar PV (W)"
                        stroke="#0D9488"
                        fill="#CCFBF1"
                      />
                    )}
                    {st !== "grid_tie_solar" && (
                      <Area
                        type="monotone"
                        dataKey="avg_load_w"
                        name="Home Load (W)"
                        stroke="#2563EB"
                        fill="#DBEAFE"
                      />
                    )}
                    <Area
                      type="monotone"
                      dataKey="avg_grid_w"
                      name="Grid Power (W)"
                      stroke="#F59E0B"
                      fill="#FEF3C7"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Complaint Investigation */}
            <Card>
              <div className="mb-3">
                <h3 className="text-base font-bold text-[#14213D]">
                  Customer Complaint Investigation
                </h3>
                <p className="mt-0.5 text-xs text-[#64748B]">
                  Select a common customer complaint to see telemetry proof, root cause, and what
                  telemetry cannot measure directly.
                </p>
              </div>
              <div className="flex flex-wrap gap-3">
                <select
                  value={complaint}
                  onChange={(e) => setComplaint(e.target.value)}
                  className="min-w-[260px] flex-1 rounded-xl border border-[#E5EAF1] bg-white px-3.5 py-2.5 text-sm text-[#14213D]"
                >
                  {energyData.complaint_categories.map((c: string) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
                <button
                  onClick={runInvestigation}
                  className="rounded-xl bg-[#2563EB] px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700"
                >
                  Investigate Complaint
                </button>
              </div>

              {investigation && (
                <div className="mt-5 space-y-4">
                  <div className="rounded-xl border border-teal-200 bg-teal-50/40 p-4">
                    <div className="text-xs font-bold uppercase tracking-wider text-[#0D9488]">
                      Recommended Next Step
                    </div>
                    <p className="mt-1 text-sm leading-relaxed text-[#14213D]">
                      {investigation.recommended_next_step}
                    </p>
                  </div>

                  <WhyAccordion
                    question="Why is this happening & what information is missing from telemetry?"
                    defaultOpen={true}
                    accent="blue"
                  >
                    <div className="grid gap-4 text-xs leading-relaxed sm:grid-cols-2">
                      <div>
                        <div className="font-bold text-[#14213D]">Relevant Telemetry Evidence</div>
                        <ul className="mt-1.5 list-disc space-y-1 pl-4 text-[#64748B]">
                          {investigation.relevant_evidence.map((e: string, i: number) => (
                            <li key={i}>{e}</li>
                          ))}
                        </ul>
                      </div>
                      <div className="space-y-3">
                        <div>
                          <div className="font-bold text-[#2563EB]">Possible Explanation</div>
                          <p className="mt-1 text-[#14213D]">{investigation.possible_explanation}</p>
                        </div>
                        <div>
                          <div className="font-bold text-[#DC2626]">
                            Missing Information (Cannot Infer from Telemetry)
                          </div>
                          <p className="mt-1 text-[#64748B]">{investigation.missing_information}</p>
                        </div>
                      </div>
                    </div>
                  </WhyAccordion>
                </div>
              )}
            </Card>
          </div>
        )}
      </StatusState>
    </div>
  );
}
