import { useEffect, useState } from "react";
import { Download, Printer, Sparkles } from "lucide-react";
import { api } from "../../services/api";
import {
  Card,
  PageHeader,
  ProvenanceBadge,
  StatusState,
  WhyAccordion,
} from "../../components/ui";
import { formatInr } from "../../utils/format";

interface ApplianceRow {
  name: string;
  watts: number;
  qty: number;
  critical: boolean;
  surge_factor: number;
}

const DEFAULT_APPLIANCES: ApplianceRow[] = [
  { name: "LED Lights & Ceiling Fans", watts: 250, qty: 1, critical: true, surge_factor: 1.0 },
  { name: "Wi-Fi Router & Laptops", watts: 150, qty: 1, critical: true, surge_factor: 1.0 },
  { name: "Refrigerator (Inverter)", watts: 200, qty: 1, critical: true, surge_factor: 2.0 },
  { name: "TV / Mixer (Occasional)", watts: 400, qty: 1, critical: false, surge_factor: 1.5 },
];

export function SmartBuyingAdvisor() {
  const [areas, setAreas] = useState<string[]>([]);
  const [demos, setDemos] = useState<Array<Record<string, any>>>([]);
  const [area, setArea] = useState("Whitefield");
  const [monthlyBill, setMonthlyBill] = useState(4500);
  const [budget, setBudget] = useState(300000);
  const [roofAvail, setRoofAvail] = useState(true);
  const [roofKwp, setRoofKwp] = useState(4.0);
  const [desiredHrs, setDesiredHrs] = useState(3.0);
  const [existingInvW, setExistingInvW] = useState(0);
  const [existingBatKwh, setExistingBatKwh] = useState(0);
  const [backupTodayMin, setBackupTodayMin] = useState(0);
  const [subsidyEligible, setSubsidyEligible] = useState(true);
  const [useAppliances, setUseAppliances] = useState(false);
  const [avgLoadW, setAvgLoadW] = useState(600);
  const [peakLoadW, setPeakLoadW] = useState(1800);
  const [appliances, setAppliances] = useState<ApplianceRow[]>(DEFAULT_APPLIANCES);
  const [result, setResult] = useState<Record<string, any> | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get("/market/areas")
      .then((r) => setAreas(r.data.areas.map((a: any) => a.area)))
      .catch(() => {});
    api
      .get("/advisor/demonstrations")
      .then((r) => setDemos(r.data.demonstrations))
      .catch(() => {});
  }, []);

  async function evaluate(override?: Record<string, any>) {
    setLoading(true);
    setError(null);
    const payload = override || {
      area,
      monthly_bill_inr: monthlyBill,
      budget_inr: budget,
      roof_available: roofAvail,
      roof_kwp: roofAvail ? roofKwp : 0,
      appliances: useAppliances ? appliances : [],
      avg_load_w: useAppliances ? undefined : avgLoadW,
      peak_load_w: useAppliances ? undefined : peakLoadW,
      desired_backup_hours: desiredHrs,
      existing_inverter_w: existingInvW,
      existing_battery_kwh: existingBatKwh,
      backup_minutes_today: backupTodayMin,
      subsidy_eligible: subsidyEligible,
      save_scenario: true,
    };
    try {
      const res = await api.post("/advisor/evaluate", payload);
      setResult(res.data);
    } catch (err: any) {
      setError(err?.message || "Failed to evaluate recommendation");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    evaluate();
  }, []);

  function applyPreset(name: "whitefield" | "peenya" | "jayanagar") {
    setUseAppliances(false);
    if (name === "whitefield") {
      setArea("Whitefield");
      setMonthlyBill(4500);
      setAvgLoadW(600);
      setPeakLoadW(1800);
      setBudget(300000);
      setRoofAvail(true);
      setRoofKwp(4);
      setExistingInvW(0);
      setExistingBatKwh(0);
      setBackupTodayMin(0);
      setSubsidyEligible(true);
      evaluate({
        area: "Whitefield",
        monthly_bill_inr: 4500,
        avg_load_w: 600,
        peak_load_w: 1800,
        budget_inr: 300000,
        roof_available: true,
        roof_kwp: 4,
        backup_minutes_today: 0,
        subsidy_eligible: true,
      });
    } else if (name === "peenya") {
      setArea("Peenya Industrial Area");
      setMonthlyBill(6500);
      setAvgLoadW(900);
      setPeakLoadW(2000);
      setBudget(150000);
      setRoofAvail(true);
      setRoofKwp(3);
      setExistingInvW(0);
      setExistingBatKwh(0);
      setBackupTodayMin(0);
      setSubsidyEligible(false);
      evaluate({
        area: "Peenya Industrial Area",
        monthly_bill_inr: 6500,
        avg_load_w: 900,
        peak_load_w: 2000,
        budget_inr: 150000,
        roof_available: true,
        roof_kwp: 3,
        backup_minutes_today: 0,
        subsidy_eligible: false,
      });
    } else {
      setArea("Jayanagar");
      setMonthlyBill(1600);
      setAvgLoadW(250);
      setPeakLoadW(500);
      setBudget(50000);
      setRoofAvail(false);
      setRoofKwp(0);
      setExistingInvW(620);
      setExistingBatKwh(0.96);
      setBackupTodayMin(30);
      setSubsidyEligible(true);
      evaluate({
        area: "Jayanagar",
        monthly_bill_inr: 1600,
        avg_load_w: 250,
        peak_load_w: 500,
        budget_inr: 50000,
        roof_available: false,
        roof_kwp: 0,
        existing_inverter_w: 620,
        existing_battery_kwh: 0.96,
        backup_minutes_today: 30,
        subsidy_eligible: true,
      });
    }
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="Smart Buying Advisor"
        description="Honest household sizing, Bengaluru outage-histogram replay, and 5-year total cost comparison."
        right={
          result?.scenario_id ? (
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => window.print()}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#E5EAF1] bg-white px-3.5 py-2 text-xs font-semibold text-[#14213D] shadow-sm transition hover:bg-[#F7F9FC]"
              >
                <Printer className="h-3.5 w-3.5" /> Print
              </button>
              <a
                href={`/api/advisor/report/${result.scenario_id}/pdf`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-blue-700"
              >
                <Download className="h-3.5 w-3.5" /> Export PDF
              </a>
            </div>
          ) : null
        }
      />

      {/* Quick Presets */}
      <div className="flex flex-wrap items-center gap-2.5">
        <span className="text-xs font-semibold uppercase tracking-wider text-[#64748B]">
          Try a scenario:
        </span>
        <button
          onClick={() => applyPreset("whitefield")}
          className="rounded-xl border border-blue-200 bg-blue-50/70 px-3.5 py-2 text-xs font-semibold text-[#2563EB] transition hover:bg-blue-100"
        >
          Whitefield Home (₹4,500 bill)
        </button>
        <button
          onClick={() => applyPreset("peenya")}
          className="rounded-xl border border-blue-200 bg-blue-50/70 px-3.5 py-2 text-xs font-semibold text-[#2563EB] transition hover:bg-blue-100"
        >
          Peenya Workshop (₹6,500, ₹1.5L budget)
        </button>
        <button
          onClick={() => applyPreset("jayanagar")}
          className="rounded-xl border border-teal-200 bg-teal-50/70 px-3.5 py-2 text-xs font-semibold text-[#0D9488] transition hover:bg-teal-100"
        >
          Jayanagar Flat (Buy Nothing Wins)
        </button>
      </div>

      {/* Step 1 Form — Airy Grid */}
      <Card>
        <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-[#14213D]">1. Household Details</h3>
            <p className="mt-0.5 text-xs text-[#64748B]">
              Enter your locality, bill, roof space, and backup needs to compare real Suryavolt
              options.
            </p>
          </div>
          <ProvenanceBadge type="user_assumption" />
        </div>

        <div className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
          <label className="block">
            <span className="text-xs font-semibold text-[#64748B]">Bengaluru Area</span>
            <select
              value={area}
              onChange={(e) => setArea(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-[#E5EAF1] bg-white px-3 py-2.5 text-sm text-[#14213D] focus:border-[#2563EB] focus:outline-none"
            >
              {areas.map((a) => (
                <option key={a} value={a}>
                  {a}
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="text-xs font-semibold text-[#64748B]">Monthly Bill (₹)</span>
            <input
              type="number"
              value={monthlyBill}
              onChange={(e) => setMonthlyBill(Number(e.target.value))}
              className="mt-1.5 w-full rounded-xl border border-[#E5EAF1] px-3 py-2.5 text-sm text-[#14213D] focus:border-[#2563EB] focus:outline-none"
            />
          </label>
          <label className="block">
            <span className="text-xs font-semibold text-[#64748B]">Budget (₹, 0 = no cap)</span>
            <input
              type="number"
              value={budget}
              onChange={(e) => setBudget(Number(e.target.value))}
              className="mt-1.5 w-full rounded-xl border border-[#E5EAF1] px-3 py-2.5 text-sm text-[#14213D] focus:border-[#2563EB] focus:outline-none"
            />
          </label>
          <label className="block">
            <span className="text-xs font-semibold text-[#64748B]">Roof Space (kWp, 0 = Flat)</span>
            <input
              type="number"
              step="0.5"
              value={roofAvail ? roofKwp : 0}
              onChange={(e) => {
                const v = Number(e.target.value);
                setRoofKwp(v);
                setRoofAvail(v > 0);
              }}
              className="mt-1.5 w-full rounded-xl border border-[#E5EAF1] px-3 py-2.5 text-sm text-[#14213D] focus:border-[#2563EB] focus:outline-none"
            />
          </label>
        </div>

        {/* Load Inputs */}
        <div className="mt-5 rounded-xl border border-[#E5EAF1] bg-[#F7F9FC]/70 p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-xs font-semibold text-[#14213D]">
              <input
                type="checkbox"
                checked={useAppliances}
                onChange={(e) => setUseAppliances(e.target.checked)}
                className="rounded border-slate-300"
              />
              Build load from individual appliances instead of watts
            </label>
            <label className="flex items-center gap-2 text-xs font-medium text-[#14213D]">
              <input
                type="checkbox"
                checked={subsidyEligible}
                onChange={(e) => setSubsidyEligible(e.target.checked)}
                className="rounded border-slate-300"
              />
              Eligible for PM Surya Ghar residential subsidy
            </label>
          </div>

          {!useAppliances ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
              <label className="block">
                <span className="text-xs font-semibold text-[#64748B]">Avg Load (W)</span>
                <input
                  type="number"
                  value={avgLoadW}
                  onChange={(e) => setAvgLoadW(Number(e.target.value))}
                  className="mt-1 w-full rounded-xl border border-[#E5EAF1] bg-white px-3 py-2 text-sm"
                />
              </label>
              <label className="block">
                <span className="text-xs font-semibold text-[#64748B]">Peak Load (W)</span>
                <input
                  type="number"
                  value={peakLoadW}
                  onChange={(e) => setPeakLoadW(Number(e.target.value))}
                  className="mt-1 w-full rounded-xl border border-[#E5EAF1] bg-white px-3 py-2 text-sm"
                />
              </label>
              <label className="block">
                <span className="text-xs font-semibold text-[#64748B]">Desired Backup (hrs)</span>
                <input
                  type="number"
                  step="0.5"
                  value={desiredHrs}
                  onChange={(e) => setDesiredHrs(Number(e.target.value))}
                  className="mt-1 w-full rounded-xl border border-[#E5EAF1] bg-white px-3 py-2 text-sm"
                />
              </label>
              <label className="block">
                <span className="text-xs font-semibold text-[#64748B]">Backup Today (min)</span>
                <input
                  type="number"
                  value={backupTodayMin}
                  onChange={(e) => setBackupTodayMin(Number(e.target.value))}
                  className="mt-1 w-full rounded-xl border border-[#E5EAF1] bg-white px-3 py-2 text-sm"
                />
              </label>
            </div>
          ) : (
            <div className="space-y-2 text-xs">
              {appliances.map((ap, i) => (
                <div key={i} className="grid grid-cols-4 gap-2">
                  <input
                    value={ap.name}
                    onChange={(e) =>
                      setAppliances((prev) =>
                        prev.map((x, j) => (j === i ? { ...x, name: e.target.value } : x))
                      )
                    }
                    className="rounded-lg border border-[#E5EAF1] bg-white px-2.5 py-1.5"
                  />
                  <input
                    type="number"
                    value={ap.watts}
                    onChange={(e) =>
                      setAppliances((prev) =>
                        prev.map((x, j) => (j === i ? { ...x, watts: Number(e.target.value) } : x))
                      )
                    }
                    className="rounded-lg border border-[#E5EAF1] bg-white px-2.5 py-1.5"
                  />
                  <input
                    type="number"
                    value={ap.qty}
                    onChange={(e) =>
                      setAppliances((prev) =>
                        prev.map((x, j) => (j === i ? { ...x, qty: Number(e.target.value) } : x))
                      )
                    }
                    className="rounded-lg border border-[#E5EAF1] bg-white px-2.5 py-1.5"
                  />
                  <label className="flex items-center gap-1.5 font-medium">
                    <input
                      type="checkbox"
                      checked={ap.critical}
                      onChange={(e) =>
                        setAppliances((prev) =>
                          prev.map((x, j) => (j === i ? { ...x, critical: e.target.checked } : x))
                        )
                      }
                    />{" "}
                    Critical
                  </label>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-4 text-xs text-[#64748B]">
            <label className="flex items-center gap-2">
              <span>Existing Inverter (W):</span>
              <input
                type="number"
                min={0}
                value={existingInvW}
                onChange={(e) => setExistingInvW(Math.max(0, Number(e.target.value) || 0))}
                className="w-24 rounded-lg border border-[#E5EAF1] px-2.5 py-1.5 text-xs text-[#14213D]"
              />
            </label>
            <label className="flex items-center gap-2">
              <span>Existing Battery (kWh):</span>
              <input
                type="number"
                min={0}
                step="0.1"
                value={existingBatKwh}
                onChange={(e) => setExistingBatKwh(Math.max(0, Number(e.target.value) || 0))}
                className="w-24 rounded-lg border border-[#E5EAF1] px-2.5 py-1.5 text-xs text-[#14213D]"
              />
            </label>
          </div>
          <button
            onClick={() => evaluate()}
            className="inline-flex items-center gap-2 rounded-xl bg-[#2563EB] px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700"
          >
            <Sparkles className="h-4 w-4" /> Recalculate Options
          </button>
        </div>
      </Card>

      <StatusState loading={loading} error={error} empty={!result}>
        {result && (
          <div className="space-y-8">
            {/* Step 6 Verdict Card */}
            <Card className="border-2 border-[#0D9488] bg-teal-50/25">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <span className="inline-block rounded-full bg-[#0D9488] px-3 py-1 text-[11px] font-bold tracking-wide text-white">
                    {result.recommendation.buy_nothing_better
                      ? "BUY NOTHING RECOMMENDED"
                      : "BEST FIT RECOMMENDED"}
                  </span>
                  <h3 className="mt-2.5 text-2xl font-bold text-[#14213D]">
                    {result.recommendation.recommended_option}
                  </h3>
                </div>
                <ProvenanceBadge type="calculated" />
              </div>

              <p className="mt-3 text-sm leading-relaxed text-[#14213D]">
                {result.recommendation.why_recommended}
              </p>

              <div className="mt-5 space-y-3">
                <WhyAccordion
                  question="Why is this the best fit across technical, budget & 5-year criteria?"
                  defaultOpen={true}
                  accent="teal"
                >
                  <div className="grid gap-3 text-xs sm:grid-cols-3">
                    <div className="rounded-xl border border-[#E5EAF1] bg-white p-3.5">
                      <div className="font-bold uppercase tracking-wider text-[#64748B]">
                        Best Technical Fit
                      </div>
                      <div className="mt-1 font-semibold text-[#14213D]">
                        {result.recommendation.best_technical_fit}
                      </div>
                    </div>
                    <div className="rounded-xl border border-[#E5EAF1] bg-white p-3.5">
                      <div className="font-bold uppercase tracking-wider text-[#64748B]">
                        Best Budget Fit
                      </div>
                      <div className="mt-1 font-semibold text-[#14213D]">
                        {result.recommendation.best_budget_fit}
                      </div>
                    </div>
                    <div className="rounded-xl border border-[#E5EAF1] bg-white p-3.5">
                      <div className="font-bold uppercase tracking-wider text-[#64748B]">
                        Best 5-Yr Financial Fit
                      </div>
                      <div className="mt-1 font-semibold text-[#14213D]">
                        {result.recommendation.best_long_term_financial_fit}
                      </div>
                    </div>
                  </div>
                </WhyAccordion>

                <WhyAccordion
                  question="Why these inverter VA, battery kWh & solar kWp numbers? (Engineering Math)"
                  accent="blue"
                >
                  <div className="grid gap-4 text-xs sm:grid-cols-2">
                    <div className="space-y-1.5 rounded-xl border border-[#E5EAF1] bg-white p-3.5">
                      <div className="font-bold text-[#14213D]">Load &amp; Backup Sizing</div>
                      <div className="text-[#64748B]">
                        Connected / Critical Load:{" "}
                        <strong className="text-[#14213D]">
                          {result.load_calculation.connected_load_w} W /{" "}
                          {result.load_calculation.critical_load_w} W
                        </strong>
                      </div>
                      <div className="text-[#64748B]">
                        Surge-Adjusted Peak:{" "}
                        <strong className="text-[#14213D]">
                          {result.load_calculation.surge_adjusted_peak_w} W
                        </strong>{" "}
                        → Min Inverter:{" "}
                        <strong className="text-[#14213D]">
                          {result.load_calculation.required_inverter_va} VA
                        </strong>
                      </div>
                      <div className="text-[#64748B]">
                        Required LFP Storage:{" "}
                        <strong className="text-[#14213D]">
                          {result.load_calculation.required_battery_kwh_lfp} kWh
                        </strong>
                      </div>
                    </div>

                    <div className="space-y-1.5 rounded-xl border border-[#E5EAF1] bg-white p-3.5">
                      <div className="font-bold text-[#14213D]">
                        Solar Potential ({result.area_summary.area})
                      </div>
                      <div className="text-[#64748B]">
                        Recommended Array:{" "}
                        <strong className="text-[#14213D]">
                          {result.solar_analysis.recommended_kwp} kWp
                        </strong>{" "}
                        (Yield:{" "}
                        <strong className="text-[#14213D]">
                          {result.solar_analysis.benchmark_yield_kwh_per_kwp_day} kWh/kWp/d
                        </strong>
                        )
                      </div>
                      <div className="text-[#64748B]">
                        Est. Annual Generation:{" "}
                        <strong className="text-[#14213D]">
                          {result.solar_analysis.annual_generation_kwh} kWh/yr
                        </strong>
                      </div>
                      <div className="text-[#64748B]">
                        Est. Self-Consumption:{" "}
                        <strong className="text-[#14213D]">
                          {result.solar_analysis.estimated_self_consumption_kwh} kWh/yr
                        </strong>
                      </div>
                    </div>
                  </div>
                </WhyAccordion>
              </div>
            </Card>

            {/* Clean Option Cards with Expandable Explanations */}
            <div>
              <div className="mb-4">
                <h3 className="text-base font-bold text-[#14213D]">2. Compare All Options</h3>
                <p className="mt-0.5 text-xs text-[#64748B]">
                  Outage hours in the dark come from replaying your area&apos;s actual 5-minute
                  outage distribution against each option&apos;s backup runtime.
                </p>
              </div>

              <div className="space-y-4">
                {result.options.map((o: any) => (
                  <Card
                    key={o.option_code}
                    className={
                      o.is_recommended
                        ? "border-2 border-[#0D9488] bg-teal-50/15"
                        : "hover:border-blue-200"
                    }
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-2.5">
                        <h4 className="text-base font-bold text-[#14213D]">{o.title}</h4>
                        <span className="rounded-lg bg-[#F7F9FC] px-2.5 py-0.5 text-xs font-medium text-[#64748B]">
                          {o.option_group}
                        </span>
                        {o.is_recommended && (
                          <span className="rounded-full bg-[#0D9488] px-2.5 py-0.5 text-[11px] font-bold text-white">
                            BEST FIT
                          </span>
                        )}
                      </div>

                      <div className="flex flex-wrap gap-1.5">
                        {o.flags.map((f: string, idx: number) => (
                          <span
                            key={idx}
                            className="rounded-full bg-red-50 px-2.5 py-1 text-[11px] font-semibold text-[#DC2626]"
                          >
                            {f}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="mt-4 grid grid-cols-2 gap-4 rounded-xl bg-[#F7F9FC] p-4 sm:grid-cols-5">
                      <div>
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                          You Pay
                        </div>
                        <div className="mt-1 text-base font-bold text-[#14213D]">
                          {formatInr(o.initial_investment_inr)}
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                          Bill Saved / mo
                        </div>
                        <div className="mt-1 text-base font-bold text-[#16A34A]">
                          {formatInr(o.monthly_savings_inr)}
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                          Payback
                        </div>
                        <div className="mt-1 text-base font-bold text-[#14213D]">
                          {o.payback_months ? `${o.payback_months} mo` : "N/A"}
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                          Dark Hours / yr
                        </div>
                        <div className="mt-1 text-base font-bold text-[#14213D]">
                          {o.dark_hours_yr} h{" "}
                          <span className="text-xs font-normal text-[#64748B]">
                            ({o.backup_minutes}m backup)
                          </span>
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                          5-Yr Net Cost
                        </div>
                        <div className="mt-1 text-base font-bold text-[#2563EB]">
                          {formatInr(o.five_year_cost_inr)}
                        </div>
                      </div>
                    </div>

                    <div className="mt-3">
                      <WhyAccordion
                        question="Why these costs & flags? See subsidy, 3-yr cost & engineering notes"
                        accent="slate"
                      >
                        <div className="grid gap-3 text-xs sm:grid-cols-3">
                          <div>
                            <strong className="text-[#14213D]">PM Surya Ghar Subsidy:</strong>{" "}
                            <span className="text-[#16A34A]">
                              {o.subsidy_inr > 0 ? formatInr(o.subsidy_inr) : "Not applicable (₹0)"}
                            </span>
                          </div>
                          <div>
                            <strong className="text-[#14213D]">3-Year Total Cost:</strong>{" "}
                            <span>{formatInr(o.three_year_cost_inr)}</span>
                          </div>
                          <div>
                            <strong className="text-[#14213D]">Notes:</strong>{" "}
                            <span className="text-[#64748B]">
                              {Array.isArray(o.notes)
                                ? o.notes.join(" · ")
                                : typeof o.notes === "string" && o.notes.trim()
                                ? o.notes
                                : "Standard lifecycle & efficiency assumptions applied."}
                            </span>
                          </div>
                        </div>
                      </WhyAccordion>
                    </div>
                  </Card>
                ))}
              </div>
            </div>
          </div>
        )}
      </StatusState>

      {/* Step 8: Three Real Household Demonstrations */}
      <Card>
        <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-[#14213D]">
              3. Three Real Fleet Household Case Studies
            </h3>
            <p className="mt-0.5 text-xs text-[#64748B]">
              Separates measured device telemetry from hypothetical homeowner assumptions (bill,
              budget, roof).
            </p>
          </div>
          <ProvenanceBadge type="measured" />
        </div>

        <div className="grid gap-5 lg:grid-cols-3">
          {demos.map((d) => (
            <div
              key={d.device_id}
              className="flex flex-col justify-between rounded-2xl border border-[#E5EAF1] bg-[#F7F9FC]/60 p-5 transition-all duration-200 hover:bg-white hover:shadow-sm"
            >
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-[#2563EB]">
                  {d.case_title}
                </div>
                <div className="mt-1 text-base font-bold text-[#14213D]">
                  {d.device_id} · {d.measured_telemetry.sku}
                </div>
                <div className="text-xs text-[#64748B]">{d.measured_telemetry.area}</div>

                <div className="mt-3 rounded-xl border border-[#E5EAF1] bg-white p-3 text-xs">
                  <div className="font-bold text-[#0D9488]">Measured Telemetry</div>
                  <div className="mt-1 text-[#14213D]">
                    Outages: <strong>{d.measured_telemetry.outage_hours}h</strong> · P95 Load:{" "}
                    <strong>{d.measured_telemetry.p95_load_w} W</strong> · DoD:{" "}
                    <strong>{d.measured_telemetry.daily_dod_pct}%</strong>
                  </div>
                </div>

                <div className="mt-3 rounded-xl border border-teal-200 bg-teal-50/50 p-3 text-xs">
                  <span className="font-bold text-[#0D9488]">Verdict:</span>{" "}
                  <strong className="text-[#14213D]">
                    {d.evaluation.recommendation.recommended_option}
                  </strong>
                </div>
              </div>

              <div className="mt-3">
                <WhyAccordion
                  question="Why does this verdict hold & how do assumptions affect it?"
                  accent="amber"
                >
                  <div className="space-y-2 text-xs leading-relaxed">
                    <div className="rounded-lg bg-amber-50/70 p-2.5 text-amber-950">
                      <strong>Assumed Inputs:</strong> Bill{" "}
                      {formatInr(d.hypothetical_inputs.monthly_bill_inr)}/mo · Budget{" "}
                      {formatInr(d.hypothetical_inputs.budget_inr)} · Roof{" "}
                      {d.hypothetical_inputs.roof_kwp} kWp
                    </div>
                    <p className="text-[#64748B]">{d.assumption_impact}</p>
                  </div>
                </WhyAccordion>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
