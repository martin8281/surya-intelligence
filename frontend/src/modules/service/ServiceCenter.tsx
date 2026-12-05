import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../../services/api";
import {
  Card,
  PageHeader,
  PriorityPill,
  ProvenanceBadge,
  StatusState,
  WhyAccordion,
} from "../../components/ui";

interface ServiceCaseItem {
  case_id: number;
  device_id: string;
  area: string;
  system_type: string;
  sku: string;
  priority: string;
  risk_score: number;
  main_issue: string;
  tags: string[];
  evidence: string[];
  recommended_action: string;
  call_script: string;
  status: string;
  assigned_technician: string | null;
  scheduled_date: string | null;
  notes: Array<{ id: number; author: string; note: string; created_at: string }>;
}

export function ServiceCenter() {
  const [params] = useSearchParams();
  const [cases, setCases] = useState<ServiceCaseItem[]>([]);
  const [priorityFilter, setPriorityFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [search, setSearch] = useState(params.get("search") || "");
  const [selectedId, setSelectedId] = useState<string>(params.get("device") || "");
  const [detail, setDetail] = useState<Record<string, any> | null>(null);
  const [techInput, setTechInput] = useState("");
  const [schedInput, setSchedInput] = useState("");
  const [noteInput, setNoteInput] = useState("");
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function loadCases() {
    setLoading(true);
    api
      .get<{ cases: ServiceCaseItem[] }>("/service/priorities")
      .then((r) => {
        setCases(r.data.cases);
        if (!selectedId && r.data.cases.length > 0) {
          setSelectedId(r.data.cases[0].device_id);
        }
        setError(null);
      })
      .catch((err) => setError(err?.message || "Failed to load service cases"))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadCases();
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    api.get(`/service/${selectedId}`).then((r) => {
      setDetail(r.data);
      setTechInput(r.data.case.assigned_technician || "");
      setSchedInput(r.data.case.scheduled_date || "");
    });
  }, [selectedId]);

  async function patchCase(updates: Record<string, any>) {
    if (!detail?.case) return;
    setSaving(true);
    try {
      const res = await api.patch(`/service/cases/${detail.case.case_id}`, updates);
      setDetail((prev) => (prev ? { ...prev, case: res.data.case } : prev));
      setCases((prev) =>
        prev.map((c) => (c.case_id === res.data.case.case_id ? res.data.case : c))
      );
      if (updates.note) setNoteInput("");
    } finally {
      setSaving(false);
    }
  }

  const filtered = cases.filter((c) => {
    if (priorityFilter !== "ALL" && c.priority !== priorityFilter) return false;
    if (statusFilter !== "ALL" && c.status !== statusFilter) return false;
    if (search) {
      const q = search.toLowerCase();
      if (
        !c.device_id.toLowerCase().includes(q) &&
        !c.area.toLowerCase().includes(q) &&
        !c.main_issue.toLowerCase().includes(q)
      )
        return false;
    }
    return true;
  });

  return (
    <div>
      <PageHeader
        title="Service Center"
        description="Prioritised household call list, plain-English customer call scripts, and database-backed ticket workflows."
        right={<ProvenanceBadge type="llm_explanation" />}
      />

      <StatusState loading={loading} error={error} empty={false}>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left: Priority Queue */}
          <div className="space-y-4 lg:col-span-7">
            <Card>
              <div className="mb-4 flex flex-wrap items-center gap-2">
                {["ALL", "Critical", "High", "Medium", "Low"].map((p) => (
                  <button
                    key={p}
                    onClick={() => setPriorityFilter(p)}
                    className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                      priorityFilter === p
                        ? "bg-[#2563EB] text-white shadow-sm"
                        : "bg-[#F7F9FC] text-[#64748B] hover:bg-slate-100 hover:text-[#14213D]"
                    }`}
                  >
                    {p}
                  </button>
                ))}
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="ml-auto rounded-xl border border-[#E5EAF1] bg-white px-3 py-1.5 text-xs font-medium text-[#14213D]"
                >
                  <option value="ALL">All Statuses</option>
                  <option value="Open">Open</option>
                  <option value="Contacted">Contacted</option>
                  <option value="Scheduled">Scheduled</option>
                  <option value="Resolved">Resolved</option>
                </select>
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Filter ID or area..."
                  className="rounded-xl border border-[#E5EAF1] px-3 py-1.5 text-xs focus:border-[#2563EB] focus:outline-none"
                />
              </div>

              <div className="max-h-[560px] overflow-y-auto overflow-x-hidden rounded-xl border border-[#E5EAF1]">
                <table className="w-full text-left text-xs">
                  <thead className="sticky top-0 bg-[#F7F9FC] text-[#64748B]">
                    <tr className="border-b border-[#E5EAF1]">
                      <th className="px-3 py-3">Priority</th>
                      <th className="px-3 py-3">Device &amp; Area</th>
                      <th className="px-3 py-3">Main Issue</th>
                      <th className="px-3 py-3 text-right">Risk</th>
                      <th className="px-3 py-3 text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map((c) => (
                      <tr
                        key={c.case_id}
                        onClick={() => setSelectedId(c.device_id)}
                        className={`cursor-pointer border-b border-[#E5EAF1] transition-colors ${
                          selectedId === c.device_id ? "bg-[#EFF6FF]" : "hover:bg-[#F7F9FC]"
                        }`}
                      >
                        <td className="px-3 py-3 whitespace-nowrap">
                          <PriorityPill priority={c.priority} />
                        </td>
                        <td className="px-3 py-3">
                          <div className="font-semibold text-[#14213D]">{c.device_id}</div>
                          <div className="text-[11px] text-[#64748B]">
                            {c.area} · {c.sku}
                          </div>
                        </td>
                        <td className="px-3 py-3 font-medium text-[#14213D]">
                          {c.main_issue.replace(/_/g, " ")}
                        </td>
                        <td className="px-3 py-3 text-right font-semibold text-[#14213D]">
                          {c.risk_score}
                        </td>
                        <td className="px-3 py-3 text-right whitespace-nowrap">
                          <span className="rounded-lg bg-slate-100 px-2 py-1 text-[11px] font-semibold text-[#14213D]">
                            {c.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="mt-4">
                <WhyAccordion question="Why does each device have this risk score?" accent="slate">
                  <p className="text-xs leading-relaxed text-[#64748B]">
                    Risk score (0–100) uses a transparent weighted engineering rule sum: Idle Solar
                    Panels (+45), Critical Overload (+40), Fast LFP Ageing (+35), Cell Imbalance
                    (+30), Hot Lead-Acid (+25), and Solar Wasted / Under-exported (+20).
                  </p>
                </WhyAccordion>
              </div>
            </Card>
          </div>

          {/* Right: Investigation & Workflow */}
          <div className="space-y-5 lg:col-span-5">
            {detail && (
              <Card>
                <div className="flex items-start justify-between gap-3 border-b border-[#E5EAF1] pb-4">
                  <div>
                    <h3 className="text-lg font-bold text-[#14213D]">
                      {detail.case.device_id} · {detail.case.area}
                    </h3>
                    <div className="mt-1 text-xs text-[#64748B]">
                      {detail.case.sku} · Status:{" "}
                      <strong className="text-[#14213D]">{detail.case.status}</strong>
                    </div>
                  </div>
                  <PriorityPill priority={detail.case.priority} />
                </div>

                {/* Clear Immediate Summary + Customer Script */}
                <div className="mt-5 space-y-4">
                  <div className="rounded-xl border border-[#E5EAF1] bg-[#F7F9FC] p-4">
                    <div className="text-xs font-bold uppercase tracking-wider text-[#64748B]">
                      What Happened
                    </div>
                    <p className="mt-1.5 text-sm leading-relaxed text-[#14213D]">
                      {detail.ai_report.what_happened}
                    </p>
                  </div>

                  <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-4">
                    <div className="text-xs font-bold uppercase tracking-wider text-[#0D9488]">
                      What to Say to the Customer
                    </div>
                    <p className="mt-1.5 text-sm leading-relaxed text-[#14213D]">
                      {detail.ai_report.what_to_tell_customer}
                    </p>
                  </div>

                  <WhyAccordion
                    question="Why might this be happening?"
                    defaultOpen={true}
                    accent="blue"
                  >
                    <p className="text-xs leading-relaxed text-[#14213D]">
                      {detail.ai_report.why_might_it_happen}
                    </p>
                  </WhyAccordion>

                  <WhyAccordion question="What should the technician check on site?" accent="amber">
                    <ul className="list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-[#14213D]">
                      {detail.ai_report.technician_checklist.map((item: string, i: number) => (
                        <li key={i}>{item}</li>
                      ))}
                    </ul>
                  </WhyAccordion>
                </div>

                {/* Persistent Workflow Controls */}
                <div className="mt-6 space-y-3 border-t border-[#E5EAF1] pt-5 text-xs">
                  <div className="font-bold uppercase tracking-wider text-[#64748B]">
                    Workflow Actions (Saved to DB)
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      disabled={saving}
                      onClick={() => patchCase({ status: "Contacted" })}
                      className="rounded-xl bg-[#2563EB] px-3.5 py-2 font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50"
                    >
                      Mark Contacted
                    </button>
                    <button
                      disabled={saving}
                      onClick={() =>
                        patchCase({ status: "Scheduled", scheduled_date: schedInput || "2026-05-05" })
                      }
                      className="rounded-xl bg-[#0D9488] px-3.5 py-2 font-semibold text-white transition hover:bg-teal-700 disabled:opacity-50"
                    >
                      Schedule Inspection
                    </button>
                    <button
                      disabled={saving}
                      onClick={() => patchCase({ status: "Resolved" })}
                      className="rounded-xl bg-[#16A34A] px-3.5 py-2 font-semibold text-white transition hover:bg-green-700 disabled:opacity-50"
                    >
                      Mark Resolved
                    </button>
                  </div>

                  <div className="grid grid-cols-1 gap-2 pt-1 sm:grid-cols-3">
                    <input
                      value={techInput}
                      onChange={(e) => setTechInput(e.target.value)}
                      placeholder="Technician (e.g. Rohan)"
                      className="rounded-xl border border-[#E5EAF1] px-3 py-2 focus:border-[#2563EB] focus:outline-none"
                    />
                    <input
                      type="date"
                      value={schedInput}
                      onChange={(e) => setSchedInput(e.target.value)}
                      aria-label="Scheduled inspection date"
                      className="rounded-xl border border-[#E5EAF1] px-3 py-2 text-[#14213D] focus:border-[#2563EB] focus:outline-none"
                    />
                    <button
                      disabled={saving}
                      onClick={() => patchCase({ assigned_technician: techInput })}
                      className="rounded-xl border border-[#E5EAF1] bg-[#F7F9FC] px-3 py-2 font-semibold text-[#14213D] transition hover:bg-slate-100"
                    >
                      Assign Tech
                    </button>
                  </div>

                  <div className="flex gap-2">
                    <input
                      value={noteInput}
                      onChange={(e) => setNoteInput(e.target.value)}
                      placeholder="Add service note..."
                      className="flex-1 rounded-xl border border-[#E5EAF1] px-3 py-2 focus:border-[#2563EB] focus:outline-none"
                    />
                    <button
                      disabled={saving || !noteInput.trim()}
                      onClick={() => patchCase({ note: noteInput.trim() })}
                      className="rounded-xl border border-[#2563EB] px-3.5 py-2 font-semibold text-[#2563EB] transition hover:bg-blue-50 disabled:opacity-50"
                    >
                      Save Note
                    </button>
                  </div>

                  {detail.case.notes?.length > 0 && (
                    <div className="max-h-36 space-y-2 overflow-y-auto pt-1">
                      {detail.case.notes.map((n: any) => (
                        <div
                          key={n.id}
                          className="rounded-xl border border-[#E5EAF1] bg-[#F7F9FC] p-2.5 text-xs"
                        >
                          <strong className="text-[#14213D]">{n.author}:</strong>{" "}
                          <span className="text-[#64748B]">{n.note}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </Card>
            )}
          </div>
        </div>
      </StatusState>
    </div>
  );
}
