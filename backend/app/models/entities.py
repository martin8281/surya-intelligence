"""SQLAlchemy ORM entities for SURYA INTELLIGENCE."""

from __future__ import annotations

from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.session import Base


class Product(Base):
    __tablename__ = "products"

    sku: Mapped[str] = mapped_column(String(64), primary_key=True)
    category: Mapped[str] = mapped_column(String(32), index=True)
    product_name: Mapped[str] = mapped_column(String(128))
    rated_va: Mapped[float | None] = mapped_column(Float, nullable=True)
    rated_w: Mapped[float | None] = mapped_column(Float, nullable=True)
    system_voltage_v: Mapped[float | None] = mapped_column(Float, nullable=True)
    wave_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    solar_input: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    max_pv_wp: Mapped[float | None] = mapped_column(Float, nullable=True)
    smart_app: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    usable_kwh: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_inr: Mapped[int] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class Device(Base):
    __tablename__ = "devices"

    device_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    system_type: Mapped[str] = mapped_column(String(32), index=True)
    model: Mapped[str] = mapped_column(String(64))
    sku: Mapped[str] = mapped_column(String(64), ForeignKey("products.sku"))
    rated_va: Mapped[float] = mapped_column(Float)
    rated_w: Mapped[float] = mapped_column(Float)
    system_voltage_v: Mapped[float | None] = mapped_column(Float, nullable=True)
    battery_chemistry: Mapped[str] = mapped_column(String(32))
    battery_capacity_ah: Mapped[float | None] = mapped_column(Float, nullable=True)
    pv_capacity_wp: Mapped[float] = mapped_column(Float)
    output_priority: Mapped[str | None] = mapped_column(String(32), nullable=True)
    charger_priority: Mapped[str | None] = mapped_column(String(32), nullable=True)
    install_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    battery_install_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    detected_battery_replacement_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    true_battery_age_months: Mapped[float | None] = mapped_column(Float, nullable=True)
    battery_replaced_mid_year: Mapped[bool] = mapped_column(Boolean, default=False)
    area: Mapped[str] = mapped_column(String(64), index=True)
    city: Mapped[str] = mapped_column(String(32))
    area_type: Mapped[str] = mapped_column(String(32))
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    gateway_fw: Mapped[str] = mapped_column(String(16))
    app_connected: Mapped[bool] = mapped_column(Boolean, default=False)


class ServiceCase(Base):
    __tablename__ = "service_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(32), ForeignKey("devices.device_id"), unique=True, index=True)
    priority: Mapped[str] = mapped_column(String(16), index=True)
    risk_score: Mapped[int] = mapped_column(Integer)
    main_issue: Mapped[str] = mapped_column(String(128))
    tags_json: Mapped[str] = mapped_column(Text)
    evidence_json: Mapped[str] = mapped_column(Text)
    recommended_action: Mapped[str] = mapped_column(Text)
    call_script: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="Open")
    assigned_technician: Mapped[str | None] = mapped_column(String(64), nullable=True)
    scheduled_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    notes: Mapped[list["ServiceNote"]] = relationship("ServiceNote", back_populates="case", cascade="all, delete-orphan")


class ServiceNote(Base):
    __tablename__ = "service_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(Integer, ForeignKey("service_cases.id"), index=True)
    author: Mapped[str] = mapped_column(String(64), default="Service Coordinator")
    note: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    case: Mapped[ServiceCase] = relationship("ServiceCase", back_populates="notes")


class CustomerScenario(Base):
    __tablename__ = "customer_scenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    area: Mapped[str] = mapped_column(String(64))
    inputs_json: Mapped[str] = mapped_column(Text)
    result_json: Mapped[str] = mapped_column(Text)
    recommended_option: Mapped[str] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class FinancialAssumption(Base):
    __tablename__ = "financial_assumptions"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(64))
    unit: Mapped[str] = mapped_column(String(32))
    source_type: Mapped[str] = mapped_column(String(32))
    description: Mapped[str] = mapped_column(Text)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[str] = mapped_column(String(64))
    details: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
