import React, { useEffect, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  BatteryCharging,
  Bell,
  Calculator,
  ChevronRight,
  MapPin,
  Menu,
  Search,
  Settings,
  Sun,
  UserCircle2,
  Wrench,
  X,
} from "lucide-react";
import { api } from "../services/api";

const NAV_ITEMS = [
  { to: "/", label: "Fleet Overview", icon: Activity },
  { to: "/battery", label: "Battery IQ", icon: BatteryCharging },
  { to: "/energy", label: "Energy Intelligence", icon: Sun },
  { to: "/market", label: "Market Intelligence", icon: MapPin },
  { to: "/advisor", label: "Smart Buying Advisor", icon: Calculator },
  { to: "/service", label: "Service Center", icon: Wrench },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({
  children,
  dateRange,
  setDateRange,
}: {
  children: React.ReactNode;
  dateRange: string;
  setDateRange: (r: string) => void;
}) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [notifOpen, setNotifOpen] = useState(false);
  const [alerts, setAlerts] = useState<Array<{ device_id: string; area: string; main_issue: string; priority: string }>>([]);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    api
      .get("/overview")
      .then((res) => setAlerts(res.data.priority_alerts || []))
      .catch(() => {});
  }, []);

  const currentItem = NAV_ITEMS.find((n) => n.to === location.pathname) || NAV_ITEMS[0];

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    const q = search.trim().toUpperCase();
    if (!q) return;
    if (/^SV-\d{4}$/.test(q)) {
      navigate(`/battery?device=${q}`);
      setSearch("");
    } else {
      navigate(`/service?search=${encodeURIComponent(search.trim())}`);
    }
  }

  return (
    <div className="flex min-h-screen bg-[#F7F9FC] text-[#14213D]">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Left Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-[#E5EAF1] bg-white transition-transform lg:sticky lg:top-0 lg:h-screen lg:shrink-0 lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-[#E5EAF1] px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#2563EB] text-white">
              <Sun className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-[#14213D]">SURYA INTELLIGENCE</div>
              <div className="text-[11px] font-medium text-[#0D9488]">From Data to Decisions</div>
            </div>
          </div>
          <button className="lg:hidden" onClick={() => setSidebarOpen(false)}>
            <X className="h-5 w-5 text-[#64748B]" />
          </button>
        </div>

        <nav className="flex-1 space-y-1.5 p-3.5">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-150 ${
                  isActive
                    ? "bg-[#EFF6FF] text-[#2563EB] font-semibold shadow-sm"
                    : "text-[#64748B] hover:bg-[#F7F9FC] hover:text-[#14213D]"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-[#E5EAF1] p-4 text-xs text-[#64748B]">
          <div className="font-semibold text-[#14213D]">Bengaluru Connected Fleet</div>
          <div className="mt-0.5">54 Units · May 2025 – Apr 2026</div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Navbar */}
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-[#E5EAF1] bg-white px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              className="rounded-lg border border-[#E5EAF1] p-1.5 lg:hidden"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5 text-[#14213D]" />
            </button>
            <div className="flex items-center gap-1.5 text-xs font-medium text-[#64748B]">
              <span>SURYA INTELLIGENCE</span>
              <ChevronRight className="h-3.5 w-3.5" />
              <span className="font-semibold text-[#14213D]">{currentItem.label}</span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <form onSubmit={handleSearchSubmit} className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#64748B]" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Jump to SV-0004 or area..."
                className="w-48 rounded-lg border border-[#E5EAF1] bg-[#F7F9FC] py-1.5 pl-8 pr-3 text-xs text-[#14213D] placeholder-[#64748B] focus:border-[#2563EB] focus:bg-white focus:outline-none sm:w-56"
              />
            </form>

            <select
              value={dateRange}
              onChange={(e) => setDateRange(e.target.value)}
              className="rounded-lg border border-[#E5EAF1] bg-white px-2.5 py-1.5 text-xs font-medium text-[#14213D]"
              aria-label="Date range selector"
            >
              <option value="all">Full Year (May 25 – Apr 26)</option>
              <option value="6m">Last 6 Months (Nov 25 – Apr 26)</option>
              <option value="3m">Last 3 Months (Feb 26 – Apr 26)</option>
            </select>

            <div className="relative">
              <button
                onClick={() => setNotifOpen((o) => !o)}
                className="relative rounded-lg border border-[#E5EAF1] bg-white p-1.5 text-[#64748B] hover:text-[#14213D]"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {alerts.length > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-[#DC2626] text-[10px] font-bold text-white">
                    {alerts.length}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-72 rounded-xl border border-[#E5EAF1] bg-white p-3 shadow-lg">
                  <div className="mb-2 text-xs font-bold text-[#14213D]">High-Priority Fleet Alerts</div>
                  <div className="max-h-60 space-y-2 overflow-y-auto">
                    {alerts.slice(0, 6).map((a) => (
                      <button
                        key={a.device_id}
                        onClick={() => {
                          setNotifOpen(false);
                          navigate(`/service?device=${a.device_id}`);
                        }}
                        className="block w-full rounded-lg border border-[#E5EAF1] bg-[#F7F9FC] p-2 text-left hover:bg-[#EFF6FF]"
                      >
                        <div className="flex items-center justify-between text-xs font-semibold">
                          <span>{a.device_id} · {a.area}</span>
                          <span className="text-[#DC2626]">{a.priority}</span>
                        </div>
                        <div className="mt-0.5 text-[11px] text-[#64748B]">{a.main_issue}</div>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="hidden items-center gap-1.5 rounded-lg border border-[#E5EAF1] bg-[#F7F9FC] px-2.5 py-1 text-xs font-medium text-[#14213D] sm:flex">
              <UserCircle2 className="h-4 w-4 text-[#2563EB]" />
              <span>Operations Lead</span>
            </div>
          </div>
        </header>

        <main key={location.pathname} className="page-enter mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-8 sm:py-8">{children}</main>
      </div>
    </div>
  );
}
