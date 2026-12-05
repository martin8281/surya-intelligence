"""Pydantic schemas for FastAPI endpoints."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class ServiceCaseCreate(BaseModel):
    device_id: str
    priority: str = "High"
    main_issue: str
    recommended_action: str
    assigned_technician: str | None = None
    scheduled_date: str | None = None


class ServiceCasePatch(BaseModel):
    status: str | None = Field(default=None, pattern="^(Open|Contacted|Scheduled|Resolved)$")
    assigned_technician: str | None = None
    scheduled_date: str | None = None
    note: str | None = None
    author: str = "Service Team"


class ComplaintRequest(BaseModel):
    complaint: str


class ApplianceInput(BaseModel):
    name: str
    watts: float = Field(gt=0)
    qty: int = Field(default=1, ge=1)
    critical: bool = True
    surge_factor: float = Field(default=1.0, ge=1.0, le=4.0)


class AdvisorEvaluateRequest(BaseModel):
    area: str = "Whitefield"
    monthly_bill_inr: float = Field(ge=0)
    monthly_kwh: float | None = Field(default=None, ge=0)
    budget_inr: float = Field(default=0, ge=0)
    roof_available: bool = True
    roof_kwp: float = Field(default=0, ge=0, le=20)
    roof_notes: str | None = None
    appliances: list[ApplianceInput] = Field(default_factory=list)
    avg_load_w: float | None = Field(default=None, ge=0)
    peak_load_w: float | None = Field(default=None, ge=0)
    desired_backup_hours: float = Field(default=2.0, ge=0.5, le=24.0)
    existing_inverter_w: float = Field(default=0, ge=0)
    existing_battery_kwh: float = Field(default=0, ge=0)
    existing_solar_kwp: float = Field(default=0, ge=0)
    backup_minutes_today: int = Field(default=0, ge=0)
    tariff_inr_per_kwh: float = Field(default=6.15, gt=0)
    subsidy_eligible: bool = True
    save_scenario: bool = True


class AdvisorCompareRequest(BaseModel):
    scenarios: list[AdvisorEvaluateRequest]
