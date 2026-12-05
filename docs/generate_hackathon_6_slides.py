"""Generate a clean, uncluttered 6-slide 16:9 Hackathon PPTX with full Speaker Notes."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.database.seed import get_data_bundle
from ai_engine.buying_advisor.engine import build_three_demonstrations

ASSETS_DIR = PROJECT_ROOT / "docs" / "_slide_assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
OUT_PPTX = PROJECT_ROOT / "docs" / "SURYA_INTELLIGENCE_HACKATHON_2026.pptx"

C_BG = RGBColor(0xFF, 0xFF, 0xFF)
C_PANEL = RGBColor(0xF7, 0xF9, 0xFC)
C_NAVY = RGBColor(0x14, 0x21, 0x3D)
C_SLATE = RGBColor(0x64, 0x74, 0x8B)
C_BLUE = RGBColor(0x25, 0x63, 0xEB)
C_BLUE_SOFT = RGBColor(0xEF, 0xF6, 0xFF)
C_TEAL = RGBColor(0x0D, 0x94, 0x88)
C_TEAL_SOFT = RGBColor(0xF0, 0xFD, 0xFA)
C_BORDER = RGBColor(0xE5, 0xEA, 0xF1)
C_RED = RGBColor(0xDC, 0x26, 0x26)
C_AMBER = RGBColor(0xD9, 0x77, 0x06)
C_AMBER_SOFT = RGBColor(0xFF, 0xFB, 0xEB)
C_GREEN = RGBColor(0x16, 0xA3, 0x4A)
C_GREEN_SOFT = RGBColor(0xF0, 0xFD, 0xF4)

FONT = "Calibri"


def set_notes(slide, text: str) -> None:
    """Attach presenter speaking notes to a slide."""
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = text.strip()


def add_rect(slide, x, y, w, h, fill_rgb=C_PANEL, border_rgb=C_BORDER, border_pt=1.0, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded and hasattr(shp, "adjustments") and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.05
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_rgb
    if border_rgb is not None:
        shp.line.color.rgb = border_rgb
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    return shp


def add_text(slide, x, y, w, h, text, size=11, bold=False, italic=False, color=C_NAVY, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return tb


def add_chrome(slide, slide_num: int, title: str, question: str, outcome: str):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C_BG
    add_rect(slide, 0.0, 0.0, 13.333, 0.08, fill_rgb=C_BLUE, border_rgb=None, rounded=False)

    add_text(slide, 0.55, 0.20, 10.6, 0.42, title, size=22, bold=True, color=C_NAVY)
    pill = add_rect(slide, 11.45, 0.24, 1.33, 0.32, fill_rgb=C_BLUE_SOFT, border_rgb=C_BORDER)
    pill.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = pill.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = f"{slide_num} / 6"
    r.font.name = FONT
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = C_BLUE

    # Business Question Bar
    qbox = add_rect(slide, 0.55, 0.72, 12.23, 0.44, fill_rgb=C_TEAL_SOFT, border_rgb=C_TEAL, border_pt=1.0)
    qbox.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    qp = qbox.text_frame.paragraphs[0]
    r1 = qp.add_run()
    r1.text = "BUSINESS QUESTION:  "
    r1.font.name = FONT
    r1.font.size = Pt(10.5)
    r1.font.bold = True
    r1.font.color.rgb = C_TEAL
    r2 = qp.add_run()
    r2.text = question
    r2.font.name = FONT
    r2.font.size = Pt(11)
    r2.font.bold = True
    r2.font.color.rgb = C_NAVY

    # Expected Outcome Footer
    fbox = add_rect(slide, 0.55, 6.88, 12.23, 0.40, fill_rgb=C_PANEL, border_rgb=C_BORDER, border_pt=0.8)
    fbox.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    fp = fbox.text_frame.paragraphs[0]
    fr1 = fp.add_run()
    fr1.text = "Expected Outcome:  "
    fr1.font.name = FONT
    fr1.font.size = Pt(10)
    fr1.font.bold = True
    fr1.font.color.rgb = C_BLUE
    fr2 = fp.add_run()
    fr2.text = outcome
    fr2.font.name = FONT
    fr2.font.size = Pt(10)
    fr2.font.color.rgb = C_NAVY


def add_clean_table(slide, x, y, w, h, headers, rows, col_widths, font_size=10.0):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    for idx, cw in enumerate(col_widths):
        tbl.columns[idx].width = Inches(cw)

    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.10)
        cell.margin_right = Inches(0.10)
        cell.margin_top = Inches(0.06)
        cell.margin_bottom = Inches(0.06)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h_text
        r.font.name = FONT
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = C_BG

    for r_idx, row in enumerate(rows, start=1):
        bg_c = C_BG if r_idx % 2 == 1 else C_PANEL
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.10)
            cell.margin_right = Inches(0.10)
            cell.margin_top = Inches(0.07)
            cell.margin_bottom = Inches(0.07)
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT
            r.font.size = Pt(font_size)
            r.font.bold = (c_idx == 0)
            if "Critical" in str(val):
                r.font.color.rgb = C_RED
                r.font.bold = True
            else:
                r.font.color.rgb = C_NAVY
    return tbl_shape


def ensure_charts(bundle: dict, demos: list[dict]) -> dict[str, Path]:
    """Use crisp 250-DPI charts generated from verified data."""
    p1 = ASSETS_DIR / "slide1_arch.png"
    p2 = ASSETS_DIR / "slide2_risk.png"
    p4 = ASSETS_DIR / "slide4_map.png"
    p5 = ASSETS_DIR / "slide5_tco.png"
    if all(p.exists() for p in (p1, p2, p4, p5)):
        return {"s1_arch": p1, "s2_risk": p2, "s4_map": p4, "s5_tco": p5}
    from docs.generate_hackathon_6_slides import generate_charts
    return generate_charts(bundle, demos)


def build_clean_deck() -> Path:
    bundle = get_data_bundle()
    demos = build_three_demonstrations(bundle["features_df"], bundle["catalogue_df"], bundle["areas_by_name"])
    charts = ensure_charts(bundle, demos)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1 — Title & Business Vision (Clean, Calm, Executive)
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    s1.background.fill.solid()
    s1.background.fill.fore_color.rgb = C_BG
    add_rect(s1, 0.0, 0.0, 13.333, 0.12, fill_rgb=C_BLUE, border_rgb=None, rounded=False)

    tag = add_rect(s1, 0.70, 0.75, 4.9, 0.38, fill_rgb=C_BLUE_SOFT, border_rgb=C_BLUE, border_pt=0.8)
    tag.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    tp = tag.text_frame.paragraphs[0]
    tp.alignment = PP_ALIGN.CENTER
    tr = tp.add_run()
    tr.text = "INFERWORKS HACKATHON 2026  ·  THE SILENT FLEET"
    tr.font.name = FONT
    tr.font.size = Pt(10.5)
    tr.font.bold = True
    tr.font.color.rgb = C_BLUE

    add_text(s1, 0.70, 1.38, 6.0, 0.72, "SURYA INTELLIGENCE", size=40, bold=True, color=C_NAVY)
    add_text(
        s1, 0.70, 2.22, 5.8, 0.90,
        "Turning Silent Device Data into Predictive Service, Smarter Sales and Better Customer Decisions.",
        size=16.5, bold=True, color=C_TEAL,
    )
    add_text(
        s1, 0.70, 3.28, 5.6, 0.70,
        "54 Connected Bengaluru Units  ·  5.65M Telemetry Readings\nCatalogue-Backed Recommendations",
        size=12.5, color=C_SLATE,
    )

    # 4 Clean Solution Pills (2x2 grid with generous air)
    pillars = [
        ("Predictive Maintenance", "Catch risk before failure", C_RED),
        ("Customer Intelligence", "Symptom-to-action diagnostics", C_BLUE),
        ("Geospatial Sales", "Area & SKU prioritization", C_TEAL),
        ("Smart Buying Advisor", "Honest fit or 'Buy Nothing'", C_GREEN),
    ]
    for i, (pt, ps, pc) in enumerate(pillars):
        px = 0.70 + (i % 2) * 2.90
        py = 4.30 + (i // 2) * 1.15
        add_rect(s1, px, py, 2.72, 0.94, fill_rgb=C_PANEL, border_rgb=C_BORDER)
        add_rect(s1, px, py, 0.08, 0.94, fill_rgb=pc, border_rgb=None, rounded=False)
        add_text(s1, px + 0.18, py + 0.14, 2.45, 0.30, pt, size=12, bold=True, color=C_NAVY)
        add_text(s1, px + 0.18, py + 0.48, 2.45, 0.34, ps, size=10, color=C_SLATE)

    # Right Enterprise Architecture Visual
    add_rect(s1, 6.75, 0.75, 5.95, 5.80, fill_rgb=C_BG, border_rgb=C_BORDER, border_pt=1.0)
    s1.shapes.add_picture(str(charts["s1_arch"]), Inches(6.90), Inches(1.15), width=Inches(5.65))

    add_text(s1, 0.70, 6.88, 12.0, 0.35, "Suryavolt Power Systems  ·  From Data to Decisions. Smarter Energy for a Brighter Tomorrow.", size=10, color=C_SLATE)

    set_notes(s1, """
PRESENTER SCRIPT — SLIDE 1 (30 sec):
"Good afternoon judges. Suryavolt Power Systems has 54 connected units across 12 Bengaluru localities generating over 5.65 million 5-minute telemetry rows — yet service, sales, and showroom teams still operate blind.
SURYA INTELLIGENCE unifies 25 Home UPS systems, 25 Solar Hybrids, and 4 Grid-Tie inverters into one decision platform answering four real business questions:
1. Who should service call BEFORE a failure?
2. Why is each household having trouble, and what should technicians check?
3. Where in Bengaluru should sales push which product?
4. What should each customer actually buy — including when the honest answer is to buy nothing?"
""")

    # =========================================================================
    # SLIDE 2 — Predictive Maintenance (Clean Chart + 4-Row Call List)
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_chrome(
        s2, 2,
        "Predictive Maintenance: Who to Contact Before Failure",
        "Which customers are most likely to experience battery or inverter problems before they complain?",
        "Reduce unexpected failures, improve technician scheduling, and reach at-risk homes proactively.",
    )

    add_text(
        s2, 0.55, 1.28, 12.2, 0.34,
        "Prioritized 24 Critical and 4 High-risk units using cohort engineering rules + IsolationForest outlier detection.",
        size=12, bold=True, color=C_NAVY,
    )

    # Left: Chart + concise rule note
    add_rect(s2, 0.55, 1.74, 4.45, 4.35, fill_rgb=C_BG, border_rgb=C_BORDER)
    s2.shapes.add_picture(str(charts["s2_risk"]), Inches(0.65), Inches(1.82), width=Inches(4.25))

    add_rect(s2, 0.55, 6.20, 4.45, 0.54, fill_rgb=C_BLUE_SOFT, border_rgb=C_BORDER)
    add_text(s2, 0.68, 6.29, 4.20, 0.36, "Pre-swap E04 faults isolated (4 swaps) · Silent Home UPS overloads caught.", size=9.5, bold=True, color=C_BLUE)

    # Right: Clean 4-row Call List Table (ample spacing & readable 10 pt text)
    s2_headers = ["Customer / Device", "Observed Evidence", "Risk", "Recommended Action"]
    s2_rows = [
        ["SV-0044 · HELIOS-1800\nElectronic City Ph 1", "SOH 85.9% (-0.65 pts/mo), 56.7 mV imbalance, 1,524 overloads.", "Critical\n(100)", "BMS capacity & cell-balance test; shift load."],
        ["SV-0019 · HELIOS-3750\nWhitefield", "50 Ah pack full before 11 AM on 87% days (84.5% DoD); SOH 87.3%.", "Critical\n(80)", "Midday load-shift audit or 100 Ah LFP step-up."],
        ["SV-0011 · ARIA-PRO-1000\nWhitefield", "Mean temp 29.7 °C; 5,371 overloads (>800 W), no E01 fault code.", "Critical\n(75)", "Inspect ventilation, electrolyte & backup wiring."],
        ["SV-0014 · HELIOS-3750\nIndiranagar", "SOH 88.2% (-0.52 pts/mo), 71.1% DoD, 145 overload peaks.", "Critical\n(75)", "Schedule BMS check & peak-load audit."],
    ]
    add_clean_table(s2, 5.20, 1.74, 7.58, 5.00, s2_headers, s2_rows, [1.75, 2.75, 0.88, 2.20], font_size=10.0)

    set_notes(s2, """
PRESENTER SCRIPT — SLIDE 2 (Predictive Maintenance):
- Explain the 2 key engineering traps we solved before scoring risk:
  1. Mid-year battery replacements: 4 units (SV-0004, SV-0035, SV-0037, SV-0054) had batteries swapped mid-year without updating metadata. E.g., SV-0004 shows 3,925 E04 cell-imbalance errors in full-year logs, but ZERO E04 errors after its Jan 24, 2026 swap.
  2. Silent Home UPS models: 18 older/basic Home UPS units never emit E01–E05 fault codes. SV-0011 (ARIA-PRO-1000) recorded 5,371 readings above its 800 W rating (max 1,772 W) and runs at 29.7 °C (+2.9 °C warmer than peers) with zero fault codes!
- Additional high-priority calls not shown in the summary table include SV-0038 (Kengeri, 80/100), SV-0036 (Peenya, 75/100 — 29.7 °C + frequent overloads during 178.9h outages), SV-0013 (Kadugodi, 70/100), and SV-0017 (Marathahalli, 70/100).
- Fleet breakdown: 24 Critical, 4 High, 12 Medium, 14 Low.
""")

    # =========================================================================
    # SLIDE 3 — Customer Intelligence (Clean 5-Row Complaint Matrix)
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_chrome(
        s3, 3,
        "Customer Intelligence: Why Households Have Problems",
        "Why are customers experiencing different problems even when they own similar equipment?",
        "Give technicians a reason-based diagnosis before dispatch instead of guessing on site.",
    )

    # Compact 4-Step Flow Strip
    fw = [
        ("1. Symptom", C_BLUE_SOFT, C_BLUE),
        ("2. Confirmed Telemetry", C_TEAL_SOFT, C_TEAL),
        ("3. Hypothesis + Missing Info", C_AMBER_SOFT, C_AMBER),
        ("4. Targeted Action", C_GREEN_SOFT, C_GREEN),
    ]
    for i, (ft, fbg, fcol) in enumerate(fw):
        fx = 0.55 + i * 3.12
        b = add_rect(s3, fx, 1.28, 2.88, 0.40, fill_rgb=fbg, border_rgb=fcol, border_pt=1.0)
        b.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = b.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = ft
        r.font.name = FONT
        r.font.size = Pt(10.5)
        r.font.bold = True
        r.font.color.rgb = fcol

    s3_headers = ["Customer Symptom", "Evidence Investigated", "Possible Explanation", "Recommended Action"]
    s3_rows = [
        ["Second AC trips inverter", "P95/max load vs rated W & E01 count\n(SV-0011: 5,371 readings > 800 W)", "Two ACs + compressor surge exceed rating.\n(Mains vs backup wiring unmeasured)", "Move HVAC to raw mains or upgrade inverter."],
        ["Backup ends early", "SOH, daily DoD %, outages & E03 logs\n(SV-0004: 81.5% DoD in 15h zone)", "Load exceeds Wh or ageing pack depletes.\n(Exact backup appliances unmeasured)", "Audit backup load + BMS/electrolyte test."],
        ["Solar bill barely changes", "PV kWh/kWp/d, grid import & mode\n(SV-0002: 0.015 kWh/kWp/d)", "Unmonitored mains ACs, tariff slab or utility_first mode.", "Audit 3-mo BESCOM bills + net-meter status."],
        ["Battery full by 11 AM", "% days >=98% SOC by 11 AM & yield\n(SV-0019: 87.1% days, 1.73 yield)", "50 Ah LFP fills early; MPPT curtails afternoon PV.", "Shift midday chores or step up battery Ah."],
        ["Wants more capacity", "Compare P95 load, DoD % & outages\n(SV-0035: 48.6% DoD, 0 faults)", "Payoff only if overloaded or deep-cycling.\n(Budget & new appliances needed)", "Run Buying Advisor (incl. 'Buy Nothing')."],
    ]
    add_clean_table(s3, 0.55, 1.82, 12.23, 4.40, s3_headers, s3_rows, [2.35, 3.45, 3.63, 2.80], font_size=9.8)

    add_rect(s3, 0.55, 6.32, 12.23, 0.42, fill_rgb=RGBColor(0xFE, 0xF2, 0xF2), border_rgb=C_RED, border_pt=0.9)
    add_text(s3, 0.70, 6.39, 11.9, 0.28, "Guardrail: Telemetry measures inverter circuits only — it is never presented as proof of whole-home electricity bill savings.", size=10, bold=True, color=C_RED)

    set_notes(s3, """
PRESENTER SCRIPT — SLIDE 3 (Customer Intelligence):
- Walk through why two owners of the same HELIOS-3750 have completely different experiences:
  1. SV-0002 (Koramangala) has PV yield of 0.015 kWh/kWp/day despite good panels during cuts — because output/charger mode is stuck prioritizing utility, leaving its bill high. (Same on SV-0018 and SV-0021.)
  2. SV-0019 (Whitefield) hits 98% SOC before 11 AM on 87% of days, curtailing afternoon PV to 1.73 vs the 4.10 benchmark because its 50 Ah battery fills too fast.
  3. Crucially: our system explicitly separates CONFIRMED TELEMETRY (load, PV, DoD, E01/E03) from HYPOTHESIS & MISSING DATA (whole-home BESCOM meter, AC wiring on non-backup mains, lead-acid specific gravity). We never claim telemetry proves a customer's monthly bill!
""")

    # =========================================================================
    # SLIDE 4 — Geospatial Sales Intelligence (Map + Clean 3-Tier Strategy Table)
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_chrome(
        s4, 4,
        "Geospatial Sales Intelligence: Where to Sell & What",
        "Which Bengaluru locations are strongest opportunities, and which products fit each area?",
        "Replace equal marketing spend with evidence-based territory & SKU prioritization.",
    )

    # Left: Geo Map
    add_rect(s4, 0.55, 1.30, 5.15, 4.55, fill_rgb=C_BG, border_rgb=C_BORDER)
    s4.shapes.add_picture(str(charts["s4_map"]), Inches(0.63), Inches(1.36), width=Inches(4.98))

    add_rect(s4, 0.55, 5.96, 5.15, 0.78, fill_rgb=C_AMBER_SOFT, border_rgb=C_AMBER, border_pt=0.9)
    add_text(
        s4, 0.68, 6.02, 4.90, 0.66,
        "Honest Sample Caveat: Ranked on outage severity & mismatch (3–7 units/area), NOT device count. Dealer sales volume was not supplied.",
        size=9.5, bold=True, color=C_NAVY,
    )

    # Right: Clean 3-Tier Strategy Table (Spacious!)
    s4_headers = ["Tier & Target Areas", "Dataset Evidence", "Sales Opportunity", "Catalogue Product"]
    s4_rows = [
        [
            "Tier 1 — High Priority\nPeenya (93.3) · Whitefield (63.2)\nElectronic City Ph 1 (46.2)",
            "18 units · 85–179 outage hrs/yr\n16–50 cuts >1h/yr · 105–179 E05/unit\n40–67% hardware mismatch.",
            "Severe outages & voltage stress.\nUpgrade 50 Ah packs & overloaded UPS.",
            "HELIOS-3750 +\nBAT-LFP-48-100\n(ARIA-PRO-2250 no-roof)",
        ],
        [
            "Tier 2 — Moderate Backup\nKengeri (40.9) · Kadugodi (37.9)\nYelahanka (20.4)",
            "12 units · 38–53 outage hrs/yr\n9–13 cuts >1h/yr · 25–30 min median\n75% mismatch in Kengeri/Kadugodi.",
            "Balanced grid cuts + solar curtailment.\nMedium LFP + hybrid bill offset.",
            "HELIOS-2750 +\nBAT-LFP-24-100",
        ],
        [
            "Tier 3 — Solar Bill-Savers\nMarathahalli · BTM · Koramangala\nJayanagar · Sarjapur · Indiranagar",
            "24 units · 3–27 outage hrs/yr\n0–1 cut >1h/yr · 5–15 min median\n(Indiranagar: 3.2 hrs/yr).",
            "Short, rare cuts: big LFP fails ROI.\nPitch pure solar savings or retain UPS.",
            "HELIOS-GT-3K /\nHELIOS-GT-5K\n(Don't oversell LFP)",
        ],
    ]
    add_clean_table(s4, 5.90, 1.30, 6.88, 5.44, s4_headers, s4_rows, [2.05, 1.95, 1.58, 1.30], font_size=9.6)

    set_notes(s4, """
PRESENTER SCRIPT — SLIDE 4 (Geospatial Sales Intelligence):
- Why we DO NOT rank areas by unit count: Whitefield has 7 units and Peenya has 6, while Indiranagar has 4 — unit count reflects existing footprint, NOT unmet outage demand.
- Transparent Opportunity Score weights: 40% annual outage hours + 25% cuts >1 hour + 15% brownout/voltage stress + 20% upsell/mismatch share (units flagged for overload, small battery, solar wasted, or old pack).
- Exact 12-area scores:
  Tier 1: Peenya Industrial Area (93.3, 178.9h), Whitefield (63.2, 124.5h), Electronic City Phase 1 (46.2, 84.5h).
  Tier 2: Kengeri (40.9, 41.2h), Kadugodi (37.9, 52.5h), Yelahanka (20.4, 38.2h).
  Tier 3: Marathahalli (31.7, 22.2h), BTM Layout (20.6, 26.5h), Koramangala (18.2, 18.9h), Jayanagar (14.6, 9.9h), Sarjapur Road (14.1, 14.3h), Indiranagar (12.7, 3.2h).
- Explicit honesty note: 3–7 units per area is a strong feeder reliability signal, not a full market survey; dealer sales data was not provided.
""")

    # =========================================================================
    # SLIDE 5 — Smart Buying Advisor (3 Demos + TCO Chart + 6 Decisions)
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_chrome(
        s5, 5,
        "Smart Buying Advisor: What Should the Customer Buy?",
        "What is the right system for a home's load, bill, budget & roof — and when should we say 'Buy Nothing'?",
        "Prevent overselling, maximize customer trust, and match every home to its true 5-year best fit.",
    )

    # Top: 3 Spacious Household Cards (Crisp, non-cluttered text)
    cards = [
        ("SV-0011 · Whitefield (Home UPS)", "Measured: 111.3h outages · 5,371 overloads\nAssumed: ₹4.5k bill · ₹2.8L budget · 4 kWp", "ARIA-PRO-2250 + 2x BAT-TUB-100", "₹42k upfront · 0h dark · ₹3.38L 5-yr\n(Hybrid ₹2.32L = ₹3.39L 5-yr w/ solar)", C_BLUE, C_BLUE_SOFT),
        ("SV-0004 · Sarjapur Rd (Hybrid)", "Measured: 15.0h outages · 81.5% DoD\nAssumed: ₹3.5k bill · ₹1.2L budget · 4 kWp", "Keep Existing + Service Audit", "₹0 upfront · 0h dark · ₹2.10L 5-yr\nAvoids ₹2.32L hybrid; inspect battery first", C_TEAL, C_TEAL_SOFT),
        ("SV-0035 · BTM Layout (Hybrid)", "Measured: 25.1h outages · 97.5% SOH · 0 faults\nAssumed: ₹2.2k bill · ₹80k budget · 3 kWp", "BUY NOTHING (Keep Existing)", "₹0 upfront · 0h dark · ₹1.32L 5-yr\nNew UPS (₹1.66L) or Hybrid loses money", C_GREEN, C_GREEN_SOFT),
    ]
    for i, (ct, cm, cr, cw, cc, cbg) in enumerate(cards):
        cx = 0.55 + i * 4.14
        add_rect(s5, cx, 1.28, 3.95, 2.75, fill_rgb=C_BG, border_rgb=cc, border_pt=1.3)
        add_rect(s5, cx, 1.28, 3.95, 0.36, fill_rgb=cbg, border_rgb=cc, border_pt=1.0)
        add_text(s5, cx + 0.12, 1.33, 3.72, 0.26, ct, size=10.5, bold=True, color=C_NAVY)
        add_text(s5, cx + 0.12, 1.72, 3.72, 0.72, cm, size=9.2, color=C_SLATE)
        add_rect(s5, cx + 0.12, 2.50, 3.71, 0.42, fill_rgb=cbg, border_rgb=None)
        add_text(s5, cx + 0.18, 2.56, 3.58, 0.30, cr, size=10, bold=True, color=cc)
        add_text(s5, cx + 0.12, 3.00, 3.72, 0.92, cw, size=9.2, color=C_NAVY)

    # Bottom Left: 5-Yr Cost Chart
    add_rect(s5, 0.55, 4.16, 5.65, 2.58, fill_rgb=C_BG, border_rgb=C_BORDER)
    s5.shapes.add_picture(str(charts["s5_tco"]), Inches(0.65), Inches(4.24), width=Inches(5.42))

    # Bottom Right: 6 Advisory Paths (clean pill grid)
    add_rect(s5, 6.38, 4.16, 6.40, 2.58, fill_rgb=C_PANEL, border_rgb=C_BORDER)
    add_text(s5, 6.54, 4.24, 6.10, 0.28, "Six Decision Outcomes Evaluated", size=11, bold=True, color=C_NAVY)
    paths = [
        "1. Keep existing system",
        "2. Service / repair existing",
        "3. Upgrade inverter or battery",
        "4. New Home UPS (Tubular / LFP)",
        "5. Solar Hybrid or Grid-Tie",
        "6. BUY NOTHING (when honest best fit)",
    ]
    for i, pt in enumerate(paths):
        px = 6.54 + (i % 2) * 3.06
        py = 4.62 + (i // 2) * 0.50
        is_bn = (i == 5)
        b = add_rect(s5, px, py, 2.94, 0.40, fill_rgb=(C_TEAL_SOFT if is_bn else C_BG), border_rgb=(C_TEAL if is_bn else C_BORDER))
        b.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        add_text(s5, px + 0.10, py + 0.08, 2.75, 0.26, pt, size=9.5, bold=True, color=(C_TEAL if is_bn else C_NAVY))

    add_text(s5, 6.54, 6.24, 6.10, 0.40, "Note: Monthly bills, budgets, roof kWp, ₹6.15/unit tariff & subsidies are explicit demo assumptions (absent from telemetry).", size=8.8, italic=True, color=C_AMBER)

    set_notes(s5, """
PRESENTER SCRIPT — SLIDE 5 (Smart Buying Advisor — Core Slide):
- Walk through how the engine works honestly:
  1. Replays the customer's Bengaluru area 5-minute outage-length histogram against each option's backup runtime (usable kWh × 0.85 / load kW × 60) to compute true "dark hours per year".
  2. Compares 5-year total cost of ownership including lead-acid replacement at 3.5 years vs 8-year LFP life, ₹6.15/kWh tariff, 4.10 kWh/kWp/d solar yield, and PM Surya Ghar panel subsidies (₹30k/kW first 2 kW + ₹18k 3rd kW, cap ₹78k).
- Explain the 3 real fleet examples:
  • SV-0011 (Whitefield): Overworked 800 W UPS (5,371 overload readings). Keeping it risks trips (3.5h dark). Under ₹4,500 bill / ₹2.8L budget / 4 kWp roof assumptions, ARIA-PRO-2250 + 2x BAT-TUB-100 wins on 5-yr cash cost (₹3.38L), just ₹1,219 below HELIOS-3750 + BAT-LFP-48-100 + 4 kWp Solar (₹2.32L upfront, ₹2,913/mo bill saving, ₹3.39L 5-yr net). Changing roof=0 removes solar options cleanly.
  • SV-0004 (Sarjapur Rd): Swapped 50 Ah pack still cycling 81.5% DoD in a low-outage (15h) zone. Buying a ₹2.32L hybrid is overkill; keeping + inspecting/upgrading battery (₹600 config or ₹52.6k LFP) saves ₹1.8L+.
  • SV-0035 (BTM Layout): 97.5% SOH, 48.6% DoD, 0 post-swap faults. BUY NOTHING wins (₹1.32L 5-yr baseline vs ₹1.66L–₹2.03L if buying new; Grid-Tie leaves 26.5h in the dark).
""")

    # =========================================================================
    # SLIDE 6 — Limitations, What We Left Out & Business Impact
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_chrome(
        s6, 6,
        "Limitations, What We Left Out & Business Impact",
        "Which data limits must we state honestly, and how do the four modules solve Suryavolt's core challenges?",
        "Deliver trustworthy decisions without inventing missing meter, billing, or failure-date claims.",
    )

    # Left: 4 Clean Limitation Cards
    add_text(s6, 0.55, 1.26, 5.80, 0.30, "Honest Scope & Data Limitations", size=13, bold=True, color=C_NAVY)
    lims = [
        ("7,634 Anomalous Rows Cleaned", "Removed year-2000 resets & duplicates; blanked 255% SOC & -40 °C sentinels."),
        ("Legacy Gateway 1.x Gaps (12 Units)", "No SOH/cell-imbalance sensors; 235 undocumented E17/E33 codes left unmapped."),
        ("Stale Metadata & Wi-Fi Drops", "4 mid-year battery swaps lacked logs; 5 long gaps were Wi-Fi drops, not outages."),
        ("Missing Field & Failure Inputs", "No BESCOM bills, whole-home meters, roof surveys, dealer sales, or EOL failure dates."),
    ]
    for i, (lt, ld) in enumerate(lims):
        ly = 1.66 + i * 1.08
        add_rect(s6, 0.55, ly, 5.85, 0.94, fill_rgb=C_PANEL, border_rgb=C_BORDER)
        add_text(s6, 0.72, ly + 0.12, 5.50, 0.28, lt, size=11, bold=True, color=C_BLUE)
        add_text(s6, 0.72, ly + 0.44, 5.50, 0.40, ld, size=9.8, color=C_SLATE)

    # Right: 4 Business Challenge -> Solution Mapping Table
    add_text(s6, 6.65, 1.26, 6.13, 0.30, "Measurable Business Goals (Zero Invented ROI)", size=13, bold=True, color=C_NAVY)
    s6_headers = ["Business Challenge", "SURYA INTELLIGENCE Solution"]
    s6_rows = [
        ["Unexpected equipment failure", "Predictive maintenance (prioritized call list & pre-staged visits)."],
        ["Unexplained household complaints", "Customer intelligence (telemetry evidence + missing-data checks)."],
        ["Inefficient sales allocation", "Geospatial sales intelligence (outage-tier territory & SKU focus)."],
        ["Wrong or unnecessary purchases", "Smart Buying Advisor (5-yr TCO replay + honest 'Buy Nothing')."],
    ]
    add_clean_table(s6, 6.65, 1.66, 6.13, 4.18, s6_headers, s6_rows, [2.35, 3.78], font_size=10.5)

    # Closing Quote Banner
    cbox = add_rect(s6, 0.55, 6.08, 12.23, 0.64, fill_rgb=C_NAVY, border_rgb=None)
    cbox.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    cp = cbox.text_frame.paragraphs[0]
    cp.alignment = PP_ALIGN.CENTER
    cr = cp.add_run()
    cr.text = "“From silent data to proactive service. From assumptions to evidence. From selling more to recommending right.”"
    cr.font.name = FONT
    cr.font.size = Pt(13.5)
    cr.font.bold = True
    cr.font.italic = True
    cr.font.color.rgb = C_BG

    set_notes(s6, """
PRESENTER SCRIPT — SLIDE 6 (Limitations & Closing):
- Exact data-quality audit numbers (if judges ask):
  • 54 raw files -> 5,658,105 raw rows -> 5,650,471 clean rows.
  • 240 clock-reset rows dropped (SV-0054 year-2000 bug), 7,394 duplicates dropped (7,386 exact + 8 overlap).
  • 86 impossible SOC=255% readings blanked; 113 sentinel -40 °C readings blanked.
  • FW 1.x normalization: fixed inverted battery current sign, converted °F to °C, mapped err 0-6 to E00-E06 while keeping E17 (117 rows) and E33 (118 rows) unmapped in audit logs.
  • Missing data != power cut: Gateways stay battery-powered during grid cuts; all 5 gaps >30 min were home Wi-Fi drops (normal 214–231 V before/after) or SV-0054's clock reset.
- Why we didn't train a supervised remaining-useful-life (RUL) date predictor: zero labeled battery end-of-life timestamps exist in the dataset; Cohort IsolationForest + deterministic engineering rules give transparent, defensible anomaly flags instead.
- What next-phase data unlocks even stronger ROI: actual BESCOM monthly bills, net-metering logs, dealer sales volumes, and confirmed technician close-out fault labels.
- Close with the final quote cleanly.
""")

    prs.save(str(OUT_PPTX))
    return OUT_PPTX


if __name__ == "__main__":
    out = build_clean_deck()
    prs = Presentation(str(out))
    for i, sl in enumerate(prs.slides, 1):
        notes_len = len(sl.notes_slide.notes_text_frame.text)
        text_chars = sum(
            len(s.text_frame.text) for s in sl.shapes if s.has_text_frame
        ) + sum(
            len(c.text) for s in sl.shapes if s.has_table for r in s.table.rows for c in r.cells
        )
        print(f"Slide {i}: {len(sl.shapes)} shapes, on-slide chars={text_chars}, speaker notes chars={notes_len}")
    print(f"SAVED: {out}")
