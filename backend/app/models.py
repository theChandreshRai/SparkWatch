from datetime import datetime, timezone
from sqlalchemy import (Column, Integer, String, Boolean, Float, DateTime,
                        ForeignKey, UniqueConstraint, Index, Enum, CheckConstraint)
from sqlalchemy.orm import relationship
from .database import Base

# ---- Shared conventions -------------------------------------------------
# readings.value = usage DURING the interval (NOT a cumulative counter).
#   electricity -> kWh, water -> litres. Timestamps are always UTC.
ROLES = ("resident", "manager", "admin")
METER_TYPES = ("electricity", "water")
SOURCES = ("manual", "csv", "simulator")
SEVERITIES = ("low", "medium", "high")
ALERT_STATUSES = ("new", "acknowledged", "resolved")

role_enum = Enum(*ROLES, name="user_role")
meter_type_enum = Enum(*METER_TYPES, name="meter_type")
source_enum = Enum(*SOURCES, name="reading_source")
severity_enum = Enum(*SEVERITIES, name="alert_severity")
status_enum = Enum(*ALERT_STATUSES, name="alert_status")


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(role_enum, nullable=False)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)

    unit = relationship("Unit")


class Building(Base):
    __tablename__ = "buildings"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)

    floors = relationship("Floor", back_populates="building", cascade="all, delete-orphan")
    targets = relationship("Target", back_populates="building", cascade="all, delete-orphan")


class Floor(Base):
    __tablename__ = "floors"
    id = Column(Integer, primary_key=True)
    building_id = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    label = Column(String(50), nullable=False)

    building = relationship("Building", back_populates="floors")
    units = relationship("Unit", back_populates="floor", cascade="all, delete-orphan")


class Unit(Base):
    __tablename__ = "units"
    id = Column(Integer, primary_key=True)
    floor_id = Column(Integer, ForeignKey("floors.id"), nullable=False)
    name = Column(String(100), nullable=False)
    wing = Column(String(50))

    floor = relationship("Floor", back_populates="units")
    meters = relationship("Meter", back_populates="unit", cascade="all, delete-orphan")


class Meter(Base):
    __tablename__ = "meters"
    id = Column(Integer, primary_key=True)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=False)
    meter_type = Column(meter_type_enum, nullable=False)
    label = Column(String(100))
    active = Column(Boolean, default=True, nullable=False)

    unit = relationship("Unit", back_populates="meters")
    readings = relationship("Reading", back_populates="meter", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="meter", cascade="all, delete-orphan")


class Reading(Base):
    __tablename__ = "readings"
    id = Column(Integer, primary_key=True)
    meter_id = Column(Integer, ForeignKey("meters.id"), nullable=False)
    timestamp_utc = Column(DateTime(timezone=True), nullable=False)
    value = Column(Float, nullable=False)   # interval usage, never negative
    source = Column(source_enum, nullable=False)

    meter = relationship("Meter", back_populates="readings")

    __table_args__ = (
        UniqueConstraint("meter_id", "timestamp_utc", name="uq_meter_time"),
        CheckConstraint("value >= 0", name="ck_reading_nonnegative"),
        Index("ix_readings_meter_time", "meter_id", "timestamp_utc"),
    )


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True)
    meter_id = Column(Integer, ForeignKey("meters.id"), nullable=False)
    reading_id = Column(Integer, ForeignKey("readings.id"), nullable=True)
    rule = Column(String(50), nullable=False)   # spike, night_usage, leak, threshold, ml_anomaly
    severity = Column(severity_enum, nullable=False)
    message = Column(String(500), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    status = Column(status_enum, default="new", nullable=False)

    meter = relationship("Meter", back_populates="alerts")


class Target(Base):
    __tablename__ = "targets"
    id = Column(Integer, primary_key=True)
    building_id = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    meter_type = Column(meter_type_enum, nullable=False)
    period_start = Column(DateTime(timezone=True), nullable=False)
    period_end = Column(DateTime(timezone=True), nullable=False)
    target_usage = Column(Float, nullable=False)

    building = relationship("Building", back_populates="targets")


# Extra table (not in the brief): lets a manager be limited to specific buildings.
class ManagerBuilding(Base):
    __tablename__ = "manager_buildings"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    building_id = Column(Integer, ForeignKey("buildings.id"), primary_key=True)