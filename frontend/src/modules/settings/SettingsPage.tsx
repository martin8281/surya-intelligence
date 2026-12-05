import { useEffect, useState } from "react";
import { api } from "../../services/api";
import {
  Card,
  KpiCard,
  PageHeader,
  ProvenanceBadge,
  StatusState,
  WhyAccordion,
} from "../../components/ui";

export function SettingsPage() {
  const [data, setData] = useState<Record<string, any> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get("/settings/assumptions")
      .then((r) => {
        setData(r.data);
        setError(null);
      })
      .catch((err) => setError(err?.message || "Failed to load settings"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader
        title="Settings, Assumptions & Data Audit"
        description="Transparent external assumptions, pipeline cleaning audit trail, and documented exclusions."
      />

      <StatusState loading={loading} error={error} empty={!data}>
        {data && (
          <div className="space-y-8">
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
              <KpiCard
                label="Raw Files Ingested"
                value={data.data_quality_report.counts.raw_files}
                sub={`${data.data_quality_report.counts.raw_rows_total.toLocaleString("en-IN")} raw rows`}
                badge="measured"
              />
              <KpiCard
                label="Clean Rows Produced"
                value={data.data_quality_report.counts.clean_rows_total.toLocaleString("en-IN")}
                sub="Deduplicated & validated"
                tone="success"
                badge="calculated"
              />
              <KpiCard
                label="Sentinel / Reset Fixes"
                value={
                  data.data_quality_report.counts.clock_reset_rows_dropped +
                  data.data_quality_report.counts.soc_over_100_blanked +
                  data.data_quality_report.counts.sentinel_temp_blanked
                }
                sub="Year-2000 clocks, 255% SOC, -40°C"
                tone="warn"
                badge="calculated"
              />
              <KpiCard
                label="Mid-Year Pack Swaps"
                value={data.data_quality_report.battery_replacements.length}
                sub="SV-0004, SV-0035, SV-0037, SV-0054"
                tone="blue"
                badge="calculated"
              />
            </div>

            <WhyAccordion
              question="Why were certain rows cleaned or excluded from analysis?"
              defaultOpen={true}
              accent="blue"
            >
              <div className="grid gap-6 text-xs leading-relaxed lg:grid-cols-2">
                <div>
                  <h4 className="mb-2 text-sm font-bold text-[#14213D]">
                    Data-Quality Pipeline Fixes
                  </h4>
                  <ul className="space-y-1.5 text-[#64748B]">
                    <li>
                      Clock resets dropped:{" "}
                      <strong className="text-[#14213D]">
                        {data.data_quality_report.counts.clock_reset_rows_dropped}
                      </strong>{" "}
                      (SV-0054 year-2000 timestamps)
                    </li>
                    <li>
                      Duplicates dropped:{" "}
                      <strong className="text-[#14213D]">
                        {data.data_quality_report.counts.total_duplicates_dropped.toLocaleString(
                          "en-IN"
                        )}
                      </strong>{" "}
                      (
                      {data.data_quality_report.counts.exact_duplicates_dropped.toLocaleString(
                        "en-IN"
                      )}{" "}
                      exact + {data.data_quality_report.counts.timestamp_overlap_duplicates_dropped}{" "}
                      overlap)
                    </li>
                    <li>
                      SOC &gt; 100% blanked:{" "}
                      <strong className="text-[#14213D]">
                        {data.data_quality_report.counts.soc_over_100_blanked}
                      </strong>{" "}
                      (all invalid 255.0 readings)
                    </li>
                    <li>
                      Sentinel temperatures (-40°C) blanked:{" "}
                      <strong className="text-[#14213D]">
                        {data.data_quality_report.counts.sentinel_temp_blanked}
                      </strong>
                    </li>
                  </ul>
                </div>

                <div>
                  <h4 className="mb-2 text-sm font-bold text-[#14213D]">What Was Excluded &amp; Why</h4>
                  <ul className="list-disc space-y-1.5 pl-4 text-[#64748B]">
                    <li>
                      <strong className="text-[#14213D]">Supervised failure-date prediction:</strong>{" "}
                      Excluded because the dataset has no labeled battery end-of-life timestamps.
                    </li>
                    <li>
                      <strong className="text-[#14213D]">Whole-home utility bill verification:</strong>{" "}
                      Telemetry measures inverter circuits only, not raw BESCOM meters.
                    </li>
                    <li>
                      <strong className="text-[#14213D]">Dealer sales &amp; market share:</strong>{" "}
                      Not supplied; Market Intelligence ranks areas strictly on observed grid
                      signals.
                    </li>
                    <li>
                      <strong className="text-[#14213D]">Undocumented FW 1.x codes (E17, E33):</strong>{" "}
                      Preserved in audit logs (117 and 118 rows) without guessing E00–E06 mappings.
                    </li>
                  </ul>
                </div>
              </div>
            </WhyAccordion>

            <Card>
              <h3 className="mb-4 text-base font-bold text-[#14213D]">
                Documented Financial &amp; Engineering Assumptions
              </h3>
              <div className="overflow-x-auto rounded-xl border border-[#E5EAF1]">
                <table className="w-full min-w-[600px] text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#E5EAF1] bg-[#F7F9FC] text-[#64748B]">
                      <th className="px-4 py-3">Parameter</th>
                      <th className="px-4 py-3">Value</th>
                      <th className="px-4 py-3">Unit</th>
                      <th className="px-4 py-3">Provenance</th>
                      <th className="px-4 py-3">Description</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.assumptions.map((a: any) => (
                      <tr key={a.key} className="border-b border-[#E5EAF1] hover:bg-[#F7F9FC]/60">
                        <td className="px-4 py-3 font-semibold text-[#14213D]">{a.key}</td>
                        <td className="px-4 py-3 font-bold text-[#2563EB]">{a.value}</td>
                        <td className="px-4 py-3 text-[#64748B]">{a.unit}</td>
                        <td className="px-4 py-3">
                          <ProvenanceBadge type={a.source_type} />
                        </td>
                        <td className="px-4 py-3 text-[#64748B]">{a.description}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )}
      </StatusState>
    </div>
  );
}
