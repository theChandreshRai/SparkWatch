"""Basic usage totals and chart data."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Alert, Floor, Meter, Reading, Unit, User
from app.schemas import DailyUsageAverage, DashboardSummary, TimeseriesPoint
from app.security import current_user, resolve_scope

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])
IST = ZoneInfo("Asia/Kolkata")


def scoped_readings(
    session: Session,
    building_id: int | None,
    from_: datetime | None,
    to: datetime | None,
    meter_type: str | None = None,
    unit_id: int | None = None,
    resident_id: int | None = None,
) -> list[tuple[Reading, str]]:
    statement = (
        select(Reading, Meter.meter_type)
        .join(Meter, Reading.meter_id == Meter.id)
        .join(Unit, Meter.unit_id == Unit.id)
        .join(Floor, Unit.floor_id == Floor.id)
    )
    if building_id is not None:
        statement = statement.where(Floor.building_id == building_id)
    if unit_id is not None:
        statement = statement.where(Unit.id == unit_id)
    if resident_id is not None:
        statement = statement.where(
            or_(Meter.assigned_user_id.is_(None), Meter.assigned_user_id == resident_id)
        )
    if meter_type is not None:
        statement = statement.where(Meter.meter_type == meter_type)
    if from_ is not None:
        statement = statement.where(Reading.timestamp_utc >= from_.astimezone(timezone.utc))
    if to is not None:
        statement = statement.where(Reading.timestamp_utc <= to.astimezone(timezone.utc))
    return list(session.execute(statement))


def check_dates(from_: datetime | None, to: datetime | None) -> None:
    if from_ is not None and to is not None and from_ > to:
        raise HTTPException(status_code=422, detail="from must be before to")


@router.get("/daily-average", response_model=DailyUsageAverage)
def daily_average(
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    """Average interval usage across the previous 14 complete IST days."""
    period_end = datetime.now(IST).replace(hour=0, minute=0, second=0, microsecond=0)
    period_start = period_end - timedelta(days=14)
    building_id, unit_id = resolve_scope(session, user, None)
    resident_id = user.id if user.role == "resident" else None
    totals = {"electricity": 0.0, "water": 0.0}
    counts = {"electricity": 0, "water": 0}
    for reading, meter_type in scoped_readings(
        session, building_id, period_start, period_end - timedelta(microseconds=1),
        unit_id=unit_id, resident_id=resident_id,
    ):
        totals[meter_type] += reading.value
        counts[meter_type] += 1
    return {
        "days": 14,
        "period_start": period_start,
        "period_end_exclusive": period_end,
        "electricity_kwh_per_day": totals["electricity"] / 14,
        "water_litres_per_day": totals["water"] / 14,
        "electricity_readings": counts["electricity"],
        "water_readings": counts["water"],
    }


@router.get("/summary", response_model=DashboardSummary)
def summary(
    building_id: int | None = Query(default=None, gt=0),
    from_: AwareDatetime | None = Query(default=None, alias="from"),
    to: AwareDatetime | None = None,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    check_dates(from_, to)
    building_id, unit_id = resolve_scope(session, user, building_id)
    totals = {"electricity": 0.0, "water": 0.0}
    resident_id = user.id if user.role == "resident" else None
    for reading, meter_type in scoped_readings(
        session, building_id, from_, to, unit_id=unit_id, resident_id=resident_id
    ):
        totals[meter_type] += reading.value

    count_query = select(func.count(Meter.id)).join(Unit).join(Floor)
    if building_id is not None:
        count_query = count_query.where(Floor.building_id == building_id)
    if unit_id is not None:
        count_query = count_query.where(Unit.id == unit_id)
    if resident_id is not None:
        count_query = count_query.where(
            or_(Meter.assigned_user_id.is_(None), Meter.assigned_user_id == resident_id)
        )
    meter_count = session.scalar(count_query) or 0
    alert_query = (
        select(func.count(Alert.id))
        .join(Meter, Alert.meter_id == Meter.id)
        .join(Unit, Meter.unit_id == Unit.id)
        .join(Floor, Unit.floor_id == Floor.id)
        .where(Alert.status.in_(("new", "acknowledged")))
    )
    if building_id is not None:
        alert_query = alert_query.where(Floor.building_id == building_id)
    if unit_id is not None:
        alert_query = alert_query.where(Unit.id == unit_id)
    if resident_id is not None:
        alert_query = alert_query.where(
            or_(Meter.assigned_user_id.is_(None), Meter.assigned_user_id == resident_id)
        )
    active_alerts = session.scalar(alert_query) or 0
    return {
        "electricity_kwh": totals["electricity"],
        "water_litres": totals["water"],
        "meter_count": meter_count,
        "active_alerts": active_alerts,
    }


@router.get("/timeseries", response_model=list[TimeseriesPoint])
def timeseries(
    meter_type: Literal["electricity", "water"],
    building_id: int | None = Query(default=None, gt=0),
    interval: Literal["hour", "day", "week", "month"] = "day",
    from_: AwareDatetime | None = Query(default=None, alias="from"),
    to: AwareDatetime | None = None,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    check_dates(from_, to)
    building_id, unit_id = resolve_scope(session, user, building_id)
    buckets: dict[datetime, float] = defaultdict(float)
    resident_id = user.id if user.role == "resident" else None
    for reading, _ in scoped_readings(
        session, building_id, from_, to, meter_type, unit_id, resident_id
    ):
        timestamp = reading.timestamp_utc
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        moment = timestamp.astimezone(IST)
        day = moment.replace(minute=0, second=0, microsecond=0)
        if interval != "hour":
            day = day.replace(hour=0)
        if interval == "week":
            day -= timedelta(days=day.weekday())
        elif interval == "month":
            day = day.replace(day=1)
        buckets[day.astimezone(timezone.utc)] += reading.value
    return [
        {"timestamp": timestamp, "usage": usage}
        for timestamp, usage in sorted(buckets.items())
    ]
