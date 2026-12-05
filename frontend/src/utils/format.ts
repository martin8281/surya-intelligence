export function formatInr(amount: number | null | undefined): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "—";
  return "₹" + new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 }).format(Math.round(amount));
}

export function formatNum(val: number | null | undefined, digits = 1): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  return new Intl.NumberFormat("en-IN", { maximumFractionDigits: digits }).format(val);
}

export function priorityBadgeClass(priority: string): string {
  switch (priority) {
    case "Critical":
      return "bg-red-50 text-[#DC2626] border-red-200";
    case "High":
      return "bg-amber-50 text-[#B45309] border-amber-200";
    case "Medium":
      return "bg-blue-50 text-[#2563EB] border-blue-200";
    default:
      return "bg-emerald-50 text-[#16A34A] border-emerald-200";
  }
}

export function systemTypeLabel(st: string): string {
  if (st === "home_ups") return "Home UPS";
  if (st === "solar_hybrid") return "Solar Hybrid";
  if (st === "grid_tie_solar") return "Grid-Tie Solar";
  return st;
}
