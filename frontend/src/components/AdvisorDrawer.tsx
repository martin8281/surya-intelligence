import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowUpRight, Calculator, Download, Sparkles, X } from "lucide-react";
import { api } from "../services/api";
import { ProvenanceBadge, StatusState, WhyAccordion } from "./ui";
import { formatInr } from "../utils/format";

export function AdvisorDrawer({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const navigate = useNavigate();
  const [areas, setAreas] = useState<string[]>([]);
  const [area, setArea] = useState("Whitefield");
  const [monthlyBill, setMonthlyBill] = useState(4500);
  const [budget, setBudget] = useState(300000);
  const [roofKwp, setRoofKwp] = useState(4.0);
  const [avgLoadW, setAvgLoadW] = useState(600);
  const [peakLoadW, setPeakLoadW] = useState(1800);
  const [backupTodayMin, setBackupTodayMin] = useState(0);
  const [subsidyEligible, setSubsidyEligible] = useState(true);
  const [result, setResult] = useState<Record<string, any> | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    if (areas.length === 0) {
      api
        .get("/market/areas")
        .then((r) => setAreas(r.data.areas.map((a: any) => a.area)))
        .catch(() => {});
    }
    if (!result) {
      evaluate();
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  async function evaluate(override?: Record<string, any>) {
    setLoading(true);
    setError(null);
    const payload = override || {
      area,
      monthly_bill_inr: Math.max(0, monthlyBill),
      budget_inr: Math.max(0, budget),
      roof_available: roofKwp > 0,
      roof_kwp: Math.max(0, roofKwp),
      avg_load_w: Math.max(0, avgLoadW),
      peak_load_w: Math.max(0, peakLoadW),
      desired_backup_hours: 3.0,
      backup_minutes_today: Math.max(0, backupTodayMin),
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

  function applyPreset(name: "whitefield" | "peenya" | "jayanagar") {
    if (name === "whitefield") {
      setArea("Whitefield");
      setMonthlyBill(4500);
      setAvgLoadW(600);
      setPeakLoadW(1800);
      setBudget(300000);
      setRoofKwp(4);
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
      setRoofKwp(3);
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
      setRoofKwp(0);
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
    <div
      className={`fixed inset-0 z-50 flex justify-end transition-opacity duration-300 ${
        open ? "pointer-events-auto opacity-100" : "pointer-events-none opacity-0"
      }`}
      aria-hidden={!open}
    >
      {/* Backdrop */}
      <div
        onClick={onClose}
        className="fixed inset-0 bg-slate-900/30 backdrop-blur-[1px] transition-opacity duration-300"
      />

      {/* Right Slide-Over Panel */}
      <aside
        role="dialog"
        aria-label="Smart Buying Advisor Quick Drawer"
        className={`relative z-10 flex h-full w-full max-w-2xl flex-col border-l border-[#E5EAF1] bg-[#F7F9FC] shadow-2xl transition-transform duration-300 ease-out ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
      >
        {/* Drawer Header */}
        <div className="flex items-center justify-between gap-3 border-b border-[#E5EAF1] bg-white px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#EFF6FF] text-[#2563EB]">
              <Calculator className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-[#14213D]">Smart Buying Advisor</h2>
              <p className="text-xs text-[#64748B]">
                Instant outage-replay recommendation right from Fleet Overview
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => {
                onClose();
                navigate("/advisor");
              }}
              className="inline-flex items-center gap-1 rounded-xl border border-[#E5EAF1] bg-white px-3 py-1.5 text-xs font-semibold text-[#2563EB] transition hover:border-[#2563EB] hover:bg-blue-50"
            >
              Full View <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
            <button
              onClick={onClose}
              aria-label="Close Smart Buying Advisor"
              className="rounded-xl border border-[#E5EAF1] bg-white p-2 text-[#64748B] transition hover:bg-slate-100 hover:text-[#14213D]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Drawer Scrollable Body */}
        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          {/* Quick Presets */}
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
              Presets:
            </span>
            <button
              onClick={() => applyPreset("whitefield")}
              className="rounded-lg border border-blue-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-[#2563EB] transition hover:bg-blue-50"
            >
              Whitefield (₹4.5k)
            </button>
            <button
              onClick={() => applyPreset("peenya")}
              className="rounded-lg border border-blue-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-[#2563EB] transition hover:bg-blue-50"
            >
              Peenya (₹1.5L cap)
            </button>
            <button
              onClick={() => applyPreset("jayanagar")}
              className="rounded-lg border border-teal-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-[#0D9488] transition hover:bg-teal-50"
            >
              Jayanagar (Buy Nothing)
            </button>
          </div>

          {/* Compact Input Form */}
          <div className="rounded-2xl border border-[#E5EAF1] bg-white p-5 shadow-sm">
            <div className="grid grid-cols-2 gap-3.5 text-xs sm:grid-cols-3">
              <label className="col-span-2 block sm:col-span-1">
                <span className="font-semibold text-[#64748B]">Bengaluru Area</span>
                <select
                  value={area}
                  onChange={(e) => setArea(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[#E5EAF1] bg-white px-3 py-2 text-xs font-medium text-[#14213D] focus:border-[#2563EB] focus:outline-none"
                >
                  {(areas.length > 0 ? areas : ["Whitefield"]).map((a) => (
                    <option key={a} value={a}>
                      {a}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block">
                <span className="font-semibold text-[#64748B]">Monthly Bill (₹)</span>
                <input
                  type="number"
                  min={0}
                  value={monthlyBill}
                  onChange={(e) => setMonthlyBill(Math.max(0, Number(e.target.value) || 0))}
                  className="mt-1 w-full rounded-xl border border-[#E5EAF1] px-3 py-2 text-xs text-[#14213D]"
                />
              </label>

              <label className="block">
                <span className="font-semibold text-[#64748B]">Budget (₹, 0 = none)</span>
                <input
                  type="number"
                  min={0}
                  value={budget}
                  onChange={(e) => setBudget(Math.max(0, Number(e.target.value) || 0))}
                  className="mt-1 w-full rounded-xl border border-[#E5EAF1] px-3 py-2 text-xs text-[#14213D]"
                />
              </label>

              <label className="block">
                <span className="font-semibold text-[#64748B]">Roof Space (kWp)</span>
                <input
                  type="number"
                  min={0}
                  step="0.5"
                  value={roofKwp}
                  onChange={(e) => setRoofKwp(Math.max(0, Number(e.target.value) || 0))}
                  className="mt-1 w-full rounded-xl border border-[#E5EAF1] px-3 py-2 text-xs text-[#14213D]"
                />
              </label>

              <label className="block">
                <span className="font-semibold text-[#64748B]">Avg / Peak (W)</span>
                <div className="mt-1 flex gap-1.5">
                  <input
                    type="number"
                    min={0}
                    value={avgLoadW}
                    onChange={(e) => setAvgLoadW(Math.max(0, Number(e.target.value) || 0))}
                    aria-label="Average Load W"
                    className="w-1/2 rounded-xl border border-[#E5EAF1] px-2.5 py-2 text-xs text-[#14213D]"
                  />
                  <input
                    type="number"
                    min={0}
                    value={peakLoadW}
                    onChange={(e) => setPeakLoadW(Math.max(0, Number(e.target.value) || 0))}
                    aria-label="Peak Load W"
                    className="w-1/2 rounded-xl border border-[#E5EAF1] px-2.5 py-2 text-xs text-[#14213D]"
                  />
                </div>
              </label>

              <label className="block">
                <span className="font-semibold text-[#64748B]">Backup Today (min)</span>
                <input
                  type="number"
                  min={0}
                  value={backupTodayMin}
                  onChange={(e) => setBackupTodayMin(Math.max(0, Number(e.target.value) || 0))}
                  className="mt-1 w-full rounded-xl border border-[#E5EAF1] px-3 py-2 text-xs text-[#14213D]"
                />
              </label>
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#E5EAF1] pt-3.5">
              <label className="flex items-center gap-2 text-xs font-medium text-[#14213D]">
                <input
                  type="checkbox"
                  checked={subsidyEligible}
                  onChange={(e) => setSubsidyEligible(e.target.checked)}
                />
                PM Surya Ghar subsidy
              </label>

              <button
                onClick={() => evaluate()}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-blue-700"
              >
                <Sparkles className="h-3.5 w-3.5" /> Calculate Best Fit
              </button>
            </div>
          </div>

          {/* Results */}
          <StatusState loading={loading} error={error} empty={!result}>
            {result && (
              <div className="space-y-4">
                {/* Verdict Box */}
                <div className="rounded-2xl border-2 border-[#0D9488] bg-white p-5 shadow-sm">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="inline-block rounded-full bg-[#0D9488] px-2.5 py-0.5 text-[10px] font-bold tracking-wide text-white">
                        {result.recommendation.buy_nothing_better
                          ? "BUY NOTHING RECOMMENDED"
                          : "BEST FIT RECOMMENDED"}
                      </span>
                      <h3 className="mt-2 text-lg font-bold text-[#14213D]">
                        {result.recommendation.recommended_option}
                      </h3>
                    </div>
                    <ProvenanceBadge type="calculated" />
                  </div>

                  <p className="mt-2 text-xs leading-relaxed text-[#14213D]">
                    {result.recommendation.why_recommended}
                  </p>

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex-1">
                      <WhyAccordion
                        question="Why is this best across technical, budget & 5-yr cost?"
                        accent="teal"
                      >
                        <div className="space-y-1.5 text-xs">
                          <div>
                            <strong>Technical Fit:</strong>{" "}
                            {result.recommendation.best_technical_fit}
                          </div>
                          <div>
                            <strong>Budget Fit:</strong> {result.recommendation.best_budget_fit}
                          </div>
                          <div>
                            <strong>5-Yr Financial Fit:</strong>{" "}
                            {result.recommendation.best_long_term_financial_fit}
                          </div>
                        </div>
                      </WhyAccordion>
                    </div>
                  </div>

                  {result.scenario_id && (
                    <div className="mt-3 border-t border-[#E5EAF1] pt-3">
                      <a
                        href={`/api/advisor/report/${result.scenario_id}/pdf`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#2563EB] hover:underline"
                      >
                        <Download className="h-3.5 w-3.5" /> Download Customer PDF Report
                      </a>
                    </div>
                  )}
                </div>

                {/* Comparison List */}
                <div className="space-y-3">
                  {result.options.map((o: any) => (
                    <div
                      key={o.option_code}
                      className={`rounded-2xl border bg-white p-4 shadow-sm ${
                        o.is_recommended ? "border-[#0D9488]" : "border-[#E5EAF1]"
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-bold text-[#14213D]">{o.title}</span>
                          {o.is_recommended && (
                            <span className="rounded-full bg-[#0D9488] px-2 py-0.5 text-[10px] font-bold text-white">
                              BEST FIT
                            </span>
                          )}
                        </div>
                        <div className="flex flex-wrap gap-1">
                          {o.flags.map((f: string, idx: number) => (
                            <span
                              key={idx}
                              className="rounded-full bg-red-50 px-2 py-0.5 text-[10px] font-semibold text-[#DC2626]"
                            >
                              {f}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div className="mt-3 grid grid-cols-4 gap-2 rounded-xl bg-[#F7F9FC] p-3 text-xs">
                        <div>
                          <div className="text-[10px] font-semibold uppercase text-[#64748B]">
                            You Pay
                          </div>
                          <div className="font-bold text-[#14213D]">
                            {formatInr(o.initial_investment_inr)}
                          </div>
                        </div>
                        <div>
                          <div className="text-[10px] font-semibold uppercase text-[#64748B]">
                            Save / mo
                          </div>
                          <div className="font-bold text-[#16A34A]">
                            {formatInr(o.monthly_savings_inr)}
                          </div>
                        </div>
                        <div>
                          <div className="text-[10px] font-semibold uppercase text-[#64748B]">
                            Dark hrs
                          </div>
                          <div className="font-bold text-[#14213D]">{o.dark_hours_yr} h</div>
                        </div>
                        <div>
                          <div className="text-[10px] font-semibold uppercase text-[#64748B]">
                            5-Yr Cost
                          </div>
                          <div className="font-bold text-[#2563EB]">
                            {formatInr(o.five_year_cost_inr)}
                          </div>
                        </div>
                      </div>

                      <div className="mt-2.5">
                        <WhyAccordion question="Why these numbers & notes?" accent="slate">
                          <p className="text-xs leading-relaxed text-[#64748B]">
                            {typeof o.notes === "string" && o.notes.trim()
                              ? o.notes
                              : "Standard lifecycle assumptions applied."}{" "}
                            · Payback: {o.payback_months ? `${o.payback_months} mo` : "N/A"} ·
                            Subsidy: {o.subsidy_inr > 0 ? formatInr(o.subsidy_inr) : "₹0"}.
                          </p>
                        </WhyAccordion>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </StatusState>
        </div>
      </aside>
    </div>
  );
}
