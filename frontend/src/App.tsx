import { useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./layouts/AppShell";
import { FleetOverview } from "./modules/fleet/FleetOverview";
import { BatteryIQ } from "./modules/battery/BatteryIQ";
import { ServiceCenter } from "./modules/service/ServiceCenter";
import { EnergyIntelligence } from "./modules/energy/EnergyIntelligence";
import { MarketIntelligence } from "./modules/market/MarketIntelligence";
import { SmartBuyingAdvisor } from "./modules/advisor/SmartBuyingAdvisor";
import { SettingsPage } from "./modules/settings/SettingsPage";

export default function App() {
  const [dateRange, setDateRange] = useState("all");

  return (
    <BrowserRouter>
      <AppShell dateRange={dateRange} setDateRange={setDateRange}>
        <Routes>
          <Route path="/" element={<FleetOverview dateRange={dateRange} />} />
          <Route path="/battery" element={<BatteryIQ dateRange={dateRange} />} />
          <Route path="/energy" element={<EnergyIntelligence />} />
          <Route path="/market" element={<MarketIntelligence />} />
          <Route path="/advisor" element={<SmartBuyingAdvisor />} />
          <Route path="/service" element={<ServiceCenter />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AppShell>
    </BrowserRouter>
  );
}
