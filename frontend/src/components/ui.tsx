import React, { useState } from "react";
import { ChevronDown } from "lucide-react";
import { priorityBadgeClass } from "../utils/format";

export function PageHeader({
  title,
  description,
  right,
}: {
  title: string;
  description: string;
  right?: React.ReactNode;
}) {
  return (
    <div className="mb-7 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#14213D] sm:text-[26px]">{title}</h1>
        <p className="mt-1.5 max-w-2xl text-sm text-[#64748B]">{description}</p>
      </div>
      {right ? <div className="flex flex-wrap items-center gap-2.5">{right}</div> : null}
    </div>
  );
}

export function Card({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`rounded-2xl border border-[#E5EAF1] bg-white p-6 shadow-sm transition-all duration-200 hover:shadow-md ${className}`}
    >
      {children}
    </div>
  );
}

export function KpiCard({
  label,
  value,
  sub,
  tone = "default",
  badge,
}: {
  label: string;
  value: string | number;
  sub?: string;
  tone?: "default" | "blue" | "teal" | "warn" | "critical" | "success";
  badge?: string;
}) {
  const colorMap = {
    default: "text-[#14213D]",
    blue: "text-[#2563EB]",
    teal: "text-[#0D9488]",
    warn: "text-[#D97706]",
    critical: "text-[#DC2626]",
    success: "text-[#16A34A]",
  };
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wider text-[#64748B]">{label}</span>
        {badge ? <ProvenanceBadge type={badge} /> : null}
      </div>
      <div className={`mt-2.5 text-2xl font-bold tracking-tight sm:text-3xl ${colorMap[tone]}`}>{value}</div>
      {sub ? <div className="mt-1.5 text-xs text-[#64748B]">{sub}</div> : null}
    </Card>
  );
}

export function WhyAccordion({
  question = "Why is this happening?",
  defaultOpen = false,
  accent = "blue",
  children,
}: {
  question?: string;
  defaultOpen?: boolean;
  accent?: "blue" | "teal" | "amber" | "slate";
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);
  const toneMap = {
    blue: "border-blue-100 bg-[#F8FAFF] hover:bg-blue-50/70 text-[#2563EB]",
    teal: "border-teal-100 bg-[#F4FBF9] hover:bg-teal-50/70 text-[#0D9488]",
    amber: "border-amber-100 bg-[#FFFDF7] hover:bg-amber-50/70 text-[#B45309]",
    slate: "border-[#E5EAF1] bg-[#F7F9FC] hover:bg-slate-100/80 text-[#14213D]",
  };
  return (
    <div className={`overflow-hidden rounded-xl border transition-colors duration-200 ${toneMap[accent].split(" ").slice(0, 2).join(" ")}`}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className={`flex w-full items-center justify-between gap-3 px-4 py-3 text-left text-sm font-semibold transition-colors duration-150 ${toneMap[accent]}`}
      >
        <span>{question}</span>
        <ChevronDown
          className={`h-4 w-4 shrink-0 transition-transform duration-300 ease-out ${open ? "rotate-180" : "rotate-0"}`}
        />
      </button>
      <div
        className={`grid transition-all duration-300 ease-out ${
          open ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0"
        }`}
      >
        <div className="overflow-hidden">
          <div className="border-t border-[#E5EAF1]/80 bg-white/90 px-4 py-3.5 text-sm leading-relaxed text-[#14213D]">
            {children}
          </div>
        </div>
      </div>
    </div>
  );
}

export function PriorityPill({ priority }: { priority: string }) {
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${priorityBadgeClass(priority)}`}>
      {priority}
    </span>
  );
}

export function ProvenanceBadge({ type }: { type: string }) {
  const styles: Record<string, string> = {
    measured: "bg-blue-50 text-[#2563EB] border-blue-200",
    calculated: "bg-teal-50 text-[#0D9488] border-teal-200",
    predicted: "bg-purple-50 text-purple-700 border-purple-200",
    llm_explanation: "bg-slate-100 text-[#14213D] border-slate-300",
    user_assumption: "bg-amber-50 text-amber-800 border-amber-200",
    external_reference: "bg-slate-50 text-[#64748B] border-[#E5EAF1]",
  };
  const labels: Record<string, string> = {
    measured: "Measured",
    calculated: "Calculated",
    predicted: "ML Predicted",
    llm_explanation: "AI Summary",
    user_assumption: "User Input",
    external_reference: "Reference",
  };
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${styles[type] || styles.external_reference}`}>
      {labels[type] || type}
    </span>
  );
}

export function StatusState({
  loading,
  error,
  empty,
  children,
}: {
  loading?: boolean;
  error?: string | null;
  empty?: boolean;
  children: React.ReactNode;
}) {
  if (loading) {
    return (
      <Card className="py-16 text-center">
        <div className="mx-auto h-8 w-8 animate-spin rounded-full border-2 border-[#2563EB] border-t-transparent" />
        <p className="mt-3 text-sm text-[#64748B]">Loading telemetry intelligence...</p>
      </Card>
    );
  }
  if (error) {
    return (
      <Card className="border-red-200 bg-red-50/40 py-10 text-center">
        <p className="text-sm font-semibold text-[#DC2626]">Backend unavailable or returned an error</p>
        <p className="mt-1 text-xs text-[#64748B]">{error}</p>
      </Card>
    );
  }
  if (empty) {
    return (
      <Card className="py-12 text-center">
        <p className="text-sm text-[#64748B]">No matching records found.</p>
      </Card>
    );
  }
  return <div className="page-enter">{children}</div>;
}
