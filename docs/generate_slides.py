"""Generate the 5-slide Hackathon PDF deck in the exact required order (Part 1 -> Part 5)."""

from __future__ import annotations

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.database.seed import get_data_bundle
from ai_engine.buying_advisor.engine import build_three_demonstrations

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PDF = PROJECT_ROOT / "docs" / "HACKATHON_5_SLIDE_DECK.pdf"


def _safe_txt(s: str) -> str:
    return str(s).replace("₹", "Rs ").replace("&", "&amp;")


def build_deck() -> Path:
    bundle = get_data_bundle()
    dq = bundle["dq_report"]
    demos = build_three_demonstrations(bundle["features_df"], bundle["catalogue_df"], bundle["areas_by_name"])
    assessments = sorted(bundle["assessments"].values(), key=lambda x: (-x["risk_score"], x["device_id"]))

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=landscape(A4),
        leftMargin=26,
        rightMargin=26,
        topMargin=22,
        bottomMargin=22,
    )
    styles = getSampleStyleSheet()
    title_st = ParagraphStyle("SlideTitle", parent=styles["Heading1"], fontSize=17, textColor=colors.HexColor("#14213D"), spaceAfter=4)
    sub_st = ParagraphStyle("SlideSub", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#0D9488"), spaceAfter=10)
    body_st = ParagraphStyle("SlideBody", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#14213D"), leading=13)
    hdr_st = ParagraphStyle("TblHdr", parent=styles["Normal"], fontSize=8, fontName="Helvetica-Bold", textColor=colors.white, leading=10)
    cell_st = ParagraphStyle("TblCell", parent=styles["Normal"], fontSize=7.8, textColor=colors.HexColor("#14213D"), leading=10.5)

    def make_table(rows, col_widths):
        wrapped = []
        for r_idx, row in enumerate(rows):
            st = hdr_st if r_idx == 0 else cell_st
            wrapped.append([Paragraph(str(c).replace("₹", "Rs "), st) for c in row])
        t = Table(wrapped, colWidths=col_widths, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14213D")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E5EAF1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    story = []

    # SLIDE 1 — PART 1: ONE-PAGE FIELD GUIDE
    story.append(Paragraph("Slide 1 · Part 1 — SURYA INTELLIGENCE Field Guide", title_st))
    story.append(Paragraph("54 Connected Units in Bengaluru (25 Home UPS · 25 Solar Hybrid · 4 Grid-Tie Solar) | May 2025 – Apr 2026", sub_st))
    story.append(make_table([
        ["Product Line", "Role & Behaviour During Power Cuts", "Sensors Available", "Key Watchouts"],
        ["<b>Home UPS</b><br/>(25 units)", "Lead-acid tubular battery; powers backup circuits during mains cuts.", "Load, mains V, temp, SOC (18 basic models emit NO fault codes).", "Silent overloads (&gt;rated W), heat &gt;=29.4 C, age &gt;=36 mo."],
        ["<b>Solar Hybrid</b><br/>(25 units)", "Solar first + LFP battery; powers home during cuts.", "Full BMS: SOH, cell imbalance (mV), PV, load, E00–E05.", "50 Ah banks fill before 11 AM &amp; age fast; mode-locked PV."],
        ["<b>Grid-Tie Solar</b><br/>(4 units)", "Exports/offsets daytime load; switches OFF in power cuts.", "PV, grid voltage, E05 (no battery or backup load).", "Clean solar benchmark: 4.10 kWh/kWp/day."],
    ], [105, 220, 235, 220]))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "<b>Critical Telemetry Rule — Missing Data != Power Cut:</b> Gateways stay powered by the battery during outages (&lt;50 V mains). "
        "Only 5 gaps &gt;30 min exist across 5.65M rows: 4 were home Wi-Fi drops (normal 214–231 V before/after) and 1 was a 20-hr clock reset on SV-0054.",
        body_st,
    ))
    story.append(PageBreak())

    # SLIDE 2 — PART 2: PRIORITISED CALL LIST
    story.append(Paragraph("Slide 2 · Part 2 — Prioritised Household Call List (Top Urgent Cases)", title_st))
    story.append(Paragraph("Cohort-isolated engineering rules + IsolationForest outlier detection | 4 mid-year battery swaps isolated from pre-swap E04 totals", sub_st))
    top_rows = [["Priority", "Device", "Area / SKU", "Risk", "Observed Evidence", "What to Tell the Customer"]]
    for a in assessments[:7]:
        f0 = a["findings"][0] if a["findings"] else {}
        top_rows.append([
            a["priority"],
            f"<b>{a['device_id']}</b>",
            f"{a['area']}<br/>{a['sku']}",
            str(a["risk_score"]),
            f0.get("observed_behaviour", ""),
            f0.get("customer_script", ""),
        ])
    story.append(make_table(top_rows, [52, 55, 118, 35, 235, 285]))
    story.append(PageBreak())

    # SLIDE 3 — PART 3: BENGALURU AREA RANKING
    story.append(Paragraph("Slide 3 · Part 3 — Bengaluru Market Intelligence &amp; Area Ranking", title_st))
    story.append(Paragraph("Score = 40% Outage Hours + 25% Cuts &gt;1hr + 15% Voltage Stress + 20% Upsell Mismatch | Caveat: 3–7 units/area, no dealer sales data", sub_st))
    area_rows = [["Tier", "Area (n)", "Score", "Outage hrs/yr", "&gt;1hr cuts/yr", "Recommended Product &amp; Rationale"]]
    for ar in bundle["area_rankings"][:10]:
        area_rows.append([
            f"Tier {ar['tier']}",
            f"<b>{ar['area']}</b> ({ar['n_units']})",
            str(ar['opportunity_score']),
            str(ar['outage_hours_per_unit_yr']),
            str(ar['outages_gt_1h_per_unit_yr']),
            f"<b>{ar['recommended_product']}</b> — {ar['why_suitable']}",
        ])
    story.append(make_table(area_rows, [45, 130, 45, 65, 65, 430]))
    story.append(PageBreak())

    # SLIDE 4 — PART 4: SMART BUYING ADVISOR & 3 REAL DEMOS
    story.append(Paragraph("Slide 4 · Part 4 — Smart Buying Advisor &amp; Three Real Household Demonstrations", title_st))
    story.append(Paragraph("Replays 5-minute area outage histograms against battery backup minutes; strictly separates measured telemetry from hypothetical assumptions", sub_st))
    demo_rows = [["Case &amp; Unit", "Measured Telemetry (Real)", "Hypothetical Inputs (Assumed)", "Recommendation &amp; Reasoning"]]
    for d in demos:
        tm = d["measured_telemetry"]
        hi = d["hypothetical_inputs"]
        rec = d["evaluation"]["recommendation"]
        soh_str = f"{tm['latest_soh_pct']}%" if tm["latest_soh_pct"] is not None else "N/A (Lead-acid)"
        demo_rows.append([
            f"<b>{d['case_title']}</b><br/>({d['device_id']}, {tm['area']})",
            f"Outages: {tm['outage_hours']}h | P95: {tm['p95_load_w']}W<br/>DoD: {tm['daily_dod_pct']}% | SOH: {soh_str}",
            f"Bill: Rs {hi['monthly_bill_inr']:,}/mo<br/>Budget: Rs {hi['budget_inr']:,} | Roof: {hi['roof_kwp']} kWp",
            f"<b>{rec['recommended_option']}</b> (Buy nothing better: {rec['buy_nothing_better']})<br/>{rec['why_recommended']}",
        ])
    story.append(make_table(demo_rows, [160, 155, 145, 320]))
    story.append(PageBreak())

    # SLIDE 5 — PART 5: ASSUMPTIONS, DATA FIXES & EXCLUSIONS
    story.append(Paragraph("Slide 5 · Part 5 — Data-Quality Audit, Assumptions &amp; Exclusions", title_st))
    story.append(Paragraph("Every figure is traceable to 5,650,471 cleaned readings; unsupported metrics are explicitly omitted rather than invented", sub_st))
    c = dq["counts"]
    story.append(make_table([
        ["Category", "Verified Numbers / Rules", "Impact &amp; Limitations"],
        ["<b>Data Cleaning</b>", f"Raw: {c['raw_rows_total']:,} -&gt; Clean: {c['clean_rows_total']:,} (-{c['clock_reset_rows_dropped']} clock resets, -{c['total_duplicates_dropped']:,} dupes).", "Blanked 86 SOC&gt;100 &amp; 113 -40° temps without dropping rows; kept 12 legacy fw 1.x units."],
        ["<b>Battery Replacements</b>", "4 swaps detected via cycle-&gt;0 &amp; SOH-&gt;100% (SV-0004, SV-0035, SV-0037, SV-0054).", "Separated 3,925 pre-swap E04 faults on SV-0004 from its current pack."],
        ["<b>Financial Assumptions</b>", "Tariff Rs 6.15/kWh; Solar Rs 42,000/kWp; PM Surya Ghar cap Rs 78,000; 85% inv eff.", "Tariff slabs, net-metering export payouts, and site shading require local re-check."],
        ["<b>What Was Excluded</b>", "Supervised failure-date ML; dealer sales volumes; whole-home bills; codes E17/E33.", "No end-of-life failure labels exist; basic Home UPS units emit no fault codes."],
    ], [130, 325, 325]))

    doc.build(story)
    return OUT_PDF


if __name__ == "__main__":
    p = build_deck()
    print(f"Generated {p} ({p.stat().st_size:,} bytes)")
