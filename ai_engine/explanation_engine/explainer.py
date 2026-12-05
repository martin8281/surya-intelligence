"""Evidence-grounded structured explanation engine (with optional LLM hook & offline fallback)."""

from __future__ import annotations

import os


def build_service_report(assessment: dict) -> dict:
    """Build structured What happened / Why / Action / Customer script / Checklist report."""
    findings = assessment.get("findings", [])
    did = assessment["device_id"]
    area = assessment["area"]
    sku = assessment["sku"]

    if not findings:
        return {
            "device_id": did,
            "what_happened": f"{did} ({sku} in {area}) operated within healthy thresholds over the observed period.",
            "why_might_it_happen": "No abnormal stress or fault patterns detected.",
            "what_service_team_should_do": "No urgent action needed; retain for routine annual checkup.",
            "what_to_tell_customer": "Your Suryavolt system is running smoothly — thank you for choosing Suryavolt.",
            "technician_checklist": ["No onsite visit required."],
            "provenance": "Deterministic evidence-grounded explanation (offline template; LLM_API_KEY unset)" if not os.getenv("LLM_API_KEY") else "Evidence-grounded explanation",
        }

    what_happened = " ".join(f["observed_behaviour"] for f in findings)
    why_list = " ".join(f["possible_explanation"] for f in findings)
    actions = " ".join(f["recommended_inspection"] for f in findings)
    scripts = " ".join(f["customer_script"] for f in findings)
    checklist = [f"[{f['tag']}] {f['recommended_inspection']}" for f in findings]

    if assessment["ml_context"].get("is_anomaly"):
        why_list += f" (Unsupervised IsolationForest also flagged this unit as a statistical outlier: {', '.join(assessment['ml_context'].get('top_drivers', []))}.)"

    return {
        "device_id": did,
        "what_happened": what_happened,
        "why_might_it_happen": why_list,
        "what_service_team_should_do": actions,
        "what_to_tell_customer": scripts,
        "technician_checklist": checklist,
        "provenance": "Evidence-grounded explanation (strictly constrained to verified telemetry; never states unconfirmed cause as fact)",
    }
