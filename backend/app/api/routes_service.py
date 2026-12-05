"""Service Center API routes with PostgreSQL/SQLite persistence."""

from __future__ import annotations

import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database.seed import get_data_bundle
from backend.app.database.session import get_db
from backend.app.models.entities import AuditLog, Device, ServiceCase, ServiceNote
from backend.app.schemas.api_schemas import ServiceCaseCreate, ServiceCasePatch

router = APIRouter(prefix="/api/service", tags=["Service Center"])


def _serialize_case(c: ServiceCase, dev: Device) -> dict:
    return {
        "case_id": c.id,
        "device_id": c.device_id,
        "area": dev.area,
        "system_type": dev.system_type,
        "sku": dev.sku,
        "priority": c.priority,
        "risk_score": c.risk_score,
        "main_issue": c.main_issue,
        "tags": json.loads(c.tags_json),
        "evidence": json.loads(c.evidence_json),
        "recommended_action": c.recommended_action,
        "call_script": c.call_script,
        "status": c.status,
        "assigned_technician": c.assigned_technician,
        "scheduled_date": c.scheduled_date,
        "updated_at": c.updated_at.isoformat(),
        "notes": [
            {"id": n.id, "author": n.author, "note": n.note, "created_at": n.created_at.isoformat()}
            for n in sorted(c.notes, key=lambda x: x.created_at, reverse=True)
        ],
    }


@router.get("/priorities")
def list_service_priorities(
    priority: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(ServiceCase, Device).join(Device, ServiceCase.device_id == Device.device_id)
    if priority:
        q = q.filter(ServiceCase.priority == priority)
    if status:
        q = q.filter(ServiceCase.status == status)
    rows = q.all()
    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    items = [_serialize_case(c, d) for c, d in rows]
    items.sort(key=lambda x: (order.get(x["priority"], 9), -x["risk_score"], x["device_id"]))
    return {"cases": items, "total": len(items)}


@router.get("/{device_id}")
def get_service_device(device_id: str, db: Session = Depends(get_db)):
    row = (
        db.query(ServiceCase, Device)
        .join(Device, ServiceCase.device_id == Device.device_id)
        .filter(ServiceCase.device_id == device_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail=f"Service case for {device_id} not found")
    c, d = row
    bundle = get_data_bundle()
    return {
        "case": _serialize_case(c, d),
        "assessment": bundle["assessments"][device_id],
        "ai_report": bundle["reports"][device_id],
    }


@router.post("/cases")
def create_service_case(payload: ServiceCaseCreate, db: Session = Depends(get_db)):
    dev = db.query(Device).filter(Device.device_id == payload.device_id).first()
    if not dev:
        raise HTTPException(status_code=404, detail=f"Device {payload.device_id} not found")
    existing = db.query(ServiceCase).filter(ServiceCase.device_id == payload.device_id).first()
    if existing:
        existing.priority = payload.priority
        existing.main_issue = payload.main_issue
        existing.recommended_action = payload.recommended_action
        existing.assigned_technician = payload.assigned_technician
        existing.scheduled_date = payload.scheduled_date
        existing.updated_at = datetime.utcnow()
        case = existing
    else:
        case = ServiceCase(
            device_id=payload.device_id,
            priority=payload.priority,
            risk_score=50,
            main_issue=payload.main_issue,
            tags_json=json.dumps([payload.main_issue]),
            evidence_json=json.dumps([]),
            recommended_action=payload.recommended_action,
            call_script="",
            status="Open",
            assigned_technician=payload.assigned_technician,
            scheduled_date=payload.scheduled_date,
        )
        db.add(case)
    db.add(AuditLog(actor="Service Team", action="UPSERT_CASE", entity_id=payload.device_id, details=payload.main_issue))
    db.commit()
    db.refresh(case)
    return {"case": _serialize_case(case, dev)}


@router.patch("/cases/{case_id}")
def update_service_case(case_id: int, payload: ServiceCasePatch, db: Session = Depends(get_db)):
    case = db.query(ServiceCase).filter(ServiceCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    dev = db.query(Device).filter(Device.device_id == case.device_id).first()

    if payload.status is not None:
        case.status = payload.status
    if payload.assigned_technician is not None:
        case.assigned_technician = payload.assigned_technician
    if payload.scheduled_date is not None:
        case.scheduled_date = payload.scheduled_date
    if payload.note:
        db.add(ServiceNote(case_id=case.id, author=payload.author, note=payload.note))

    case.updated_at = datetime.utcnow()
    db.add(AuditLog(actor=payload.author, action="UPDATE_CASE", entity_id=case.device_id, details=f"status={case.status}"))
    db.commit()
    db.refresh(case)
    return {"case": _serialize_case(case, dev)}
