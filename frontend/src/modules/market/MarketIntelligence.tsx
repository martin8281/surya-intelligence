import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../../services/api";
import {
  Card,
  PageHeader,
  ProvenanceBadge,
  StatusState,
  WhyAccordion,
} from "../../components/ui";

export function MarketIntelligence() {
  const [rankings, setRankings] = useState<Array<Record<string, any>>>([]);
  const [weights, setWeights] = useState<Record<string, number>>({});
  const [selectedArea, setSelectedArea] = useState<Record<string, any> | null>(null);
  const [recs, setRecs] = useState<Array<Record<string, any>>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const mapRef = useRef<HTMLDivElement | null>(null);
  const leafletMapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    setLoading(true);
    Promise.all([api.get("/market/rankings"), api.get("/market/recommendations")])
      .then(([rk, rc]) => {
        setRankings(rk.data.rankings);
        setWeights(rk.data.formula_weights);
        setRecs(rc.data.recommendations);
        if (rk.data.rankings.length > 0) setSelectedArea(rk.data.rankings[0]);
        setError(null);
      })
      .catch((err) => setError(err?.message || "Failed to load market analytics"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!mapRef.current || rankings.length === 0) return;
    if (leafletMapRef.current) {
      leafletMapRef.current.remove();
      leafletMapRef.current = null;
    }
    const map = L.map(mapRef.current).setView([12.95, 77.62], 11);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    const tierColor = (t: number) => (t === 1 ? "#DC2626" : t === 2 ? "#F59E0B" : "#16A34A");
    rankings.forEach((a) => {
      const marker = L.circleMarker([a.lat, a.lon], {
        radius: 7 + a.n_units * 1.3,
        color: tierColor(a.tier),
        fillColor: tierColor(a.tier),
        fillOpacity: 0.72,
        weight: 2,
      }).addTo(map);
      marker.bindTooltip(
        `<strong>${a.area}</strong><br/>Tier ${a.tier} · Score ${a.opportunity_score}<br/>${a.outage_hours_per_unit_yr} outage hrs/yr (${a.n_units} units)`
      );
      marker.on("click", () => setSelectedArea(a));
    });

    leafletMapRef.current = map;
    return () => {
      map.remove();
      leafletMapRef.current = null;
    };
  }, [rankings]);

  return (
    <div>
      <PageHeader
        title="Market Intelligence"
        description="Bengaluru area outage tiers, opportunity scoring, and product-mix recommendations."
        right={<ProvenanceBadge type="calculated" />}
      />

      <StatusState loading={loading} error={error} empty={rankings.length === 0}>
        <div className="space-y-8">
          {/* Calm Caveat Accordion */}
          <WhyAccordion
            question="Why are these rankings directional rather than full city market share?"
            accent="amber"
          >
            <p className="text-xs leading-relaxed text-[#14213D]">
              Each area currently monitors <strong>3–7 connected Suryavolt units</strong> (54 total
              across Bengaluru). This gives a strong directional grid-reliability signal per feeder,
              not a census of total city demand. Dealer sales volumes and offline market share were
              not supplied in the dataset.
            </p>
          </WhyAccordion>

          {/* Map + Selected Area Panel */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <Card className="lg:col-span-7">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-base font-bold text-[#14213D]">
                  Interactive Bengaluru Area Map
                </h3>
                <div className="flex gap-3 text-xs font-semibold">
                  <span className="text-[#DC2626]">● Tier 1 (Heavy)</span>
                  <span className="text-[#F59E0B]">● Tier 2 (Moderate)</span>
                  <span className="text-[#16A34A]">● Tier 3 (Reliable)</span>
                </div>
              </div>
              <div
                ref={mapRef}
                className="h-80 w-full rounded-xl border border-[#E5EAF1] bg-[#F7F9FC]"
              />
            </Card>

            <Card className="lg:col-span-5">
              {selectedArea && (
                <div className="space-y-4">
                  <div className="flex items-start justify-between border-b border-[#E5EAF1] pb-3">
                    <div>
                      <h3 className="text-lg font-bold text-[#14213D]">{selectedArea.area}</h3>
                      <div className="mt-0.5 text-xs text-[#64748B]">
                        {selectedArea.area_type} · {selectedArea.n_units} connected units
                      </div>
                    </div>
                    <span className="rounded-full bg-[#EFF6FF] px-3.5 py-1.5 text-xs font-bold text-[#2563EB]">
                      Score {selectedArea.opportunity_score}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="rounded-xl bg-[#F7F9FC] p-3">
                      <div className="text-[#64748B]">Outage hrs / unit / yr</div>
                      <div className="mt-1 text-lg font-bold text-[#14213D]">
                        {selectedArea.outage_hours_per_unit_yr} h
                      </div>
                    </div>
                    <div className="rounded-xl bg-[#F7F9FC] p-3">
                      <div className="text-[#64748B]">Outages &gt; 1 hr / yr</div>
                      <div className="mt-1 text-lg font-bold text-[#14213D]">
                        {selectedArea.outages_gt_1h_per_unit_yr}
                      </div>
                    </div>
                    <div className="rounded-xl bg-[#F7F9FC] p-3">
                      <div className="text-[#64748B]">Median outage</div>
                      <div className="mt-1 text-lg font-bold text-[#14213D]">
                        {selectedArea.median_outage_min} min
                      </div>
                    </div>
                    <div className="rounded-xl bg-[#F7F9FC] p-3">
                      <div className="text-[#64748B]">Mismatch / Upsell</div>
                      <div className="mt-1 text-lg font-bold text-[#0D9488]">
                        {selectedArea.upsell_mismatch_share}%
                      </div>
                    </div>
                  </div>

                  <div className="rounded-xl border border-teal-200 bg-teal-50/40 p-3.5 text-xs">
                    <div className="font-bold uppercase tracking-wider text-[#0D9488]">
                      Best Product to Pitch
                    </div>
                    <div className="mt-1 text-sm font-bold text-[#14213D]">
                      {selectedArea.recommended_product}
                    </div>
                  </div>

                  <WhyAccordion
                    question={`Why is ${selectedArea.recommended_product} right for ${selectedArea.area}?`}
                    defaultOpen={true}
                    accent="teal"
                  >
                    <p className="text-xs leading-relaxed text-[#14213D]">
                      {selectedArea.why_suitable}
                    </p>
                  </WhyAccordion>
                </div>
              )}
            </Card>
          </div>

          {/* Outage Chart + Collapsible Scoring Math */}
          <Card>
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-bold text-[#14213D]">
                Outage Hours by Area (per unit / year)
              </h3>
              <ProvenanceBadge type="measured" />
            </div>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={rankings} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                  <XAxis type="number" tick={{ fontSize: 11, fill: "#64748B" }} />
                  <YAxis
                    dataKey="area"
                    type="category"
                    width={130}
                    tick={{ fontSize: 11, fill: "#64748B" }}
                  />
                  <Tooltip />
                  <Bar
                    dataKey="outage_hours_per_unit_yr"
                    name="Outage hrs/yr"
                    fill="#0D9488"
                    radius={[0, 6, 6, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="mt-5">
              <WhyAccordion
                question="Why did areas receive these Opportunity Scores? (Formula weights)"
                accent="blue"
              >
                <div className="space-y-3 text-xs">
                  <p className="leading-relaxed text-[#64748B]">
                    Score (0–100) uses a transparent weighted normalised index rather than raw fault
                    counts, separating grid outage severity from existing hardware mismatch:
                  </p>
                  <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                    {Object.entries(weights).map(([k, w]) => (
                      <div
                        key={k}
                        className="flex items-center justify-between rounded-xl border border-[#E5EAF1] bg-white px-3.5 py-2.5"
                      >
                        <span className="font-medium capitalize text-[#14213D]">
                          {k.replace(/_/g, " ")}
                        </span>
                        <span className="font-bold text-[#2563EB]">{Math.round(w * 100)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              </WhyAccordion>
            </div>
          </Card>

          {/* Clean Area Recommendations with expandable Why? */}
          <Card>
            <div className="mb-5">
              <h3 className="text-base font-bold text-[#14213D]">
                Area Rankings &amp; What to Sell Where
              </h3>
              <p className="mt-0.5 text-xs text-[#64748B]">
                Open any locality below to read the field evidence and sample caveat.
              </p>
            </div>

            <div className="space-y-3">
              {recs.map((r) => (
                <div
                  key={r.area}
                  className="rounded-xl border border-[#E5EAF1] bg-[#F7F9FC]/60 p-4 transition-all duration-200 hover:border-blue-200 hover:bg-white hover:shadow-sm"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex flex-wrap items-center gap-3">
                      <span className="text-sm font-bold text-[#14213D]">{r.area}</span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          r.tier === 1
                            ? "bg-red-50 text-[#DC2626]"
                            : r.tier === 2
                            ? "bg-amber-50 text-amber-800"
                            : "bg-emerald-50 text-[#16A34A]"
                        }`}
                      >
                        Tier {r.tier}
                      </span>
                      <span className="rounded-lg bg-blue-50 px-2.5 py-0.5 text-xs font-bold text-[#2563EB]">
                        Score {r.opportunity_score}
                      </span>
                    </div>
                    <span className="text-sm font-semibold text-[#0D9488]">
                      {r.recommended_product}
                    </span>
                  </div>

                  <div className="mt-3">
                    <WhyAccordion
                      question="Why pitch this here & what are the sample caveats?"
                      accent="slate"
                    >
                      <div className="grid gap-3 text-xs leading-relaxed sm:grid-cols-2">
                        <div>
                          <div className="font-bold uppercase tracking-wider text-[#0D9488]">
                            Why It Fits
                          </div>
                          <p className="mt-1 text-[#14213D]">{r.why_suitable}</p>
                        </div>
                        <div>
                          <div className="font-bold uppercase tracking-wider text-[#64748B]">
                            Telemetry Evidence &amp; Limitations
                          </div>
                          <p className="mt-1 text-[#64748B]">
                            {r.supporting_evidence} ({r.limitations})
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
      </StatusState>
    </div>
  );
}
