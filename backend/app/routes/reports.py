"""Scoped, date-filtered reading export for reports."""

import csv
import io
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Building, Floor, Meter, Unit, User
from app.routes.dashboard import scoped_readings
from app.security import current_user, resolve_scope

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])
IST = ZoneInfo("Asia/Kolkata")
HEADERS = (
    "timestamp_ist", "building", "floor", "unit", "wing", "meter_id",
    "meter_label", "meter_type", "value", "unit_of_measure", "source",
)


def safe_text(value: str | None) -> str:
    """Prevent spreadsheet formulas in names supplied by users."""
    text = value or ""
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


@router.get("/readings.csv", response_class=Response)
def export_readings_csv(
    from_date: date,
    to_date: date,
    building_id: int | None = Query(default=None, gt=0),
    meter_type: Literal["electricity", "water"] | None = None,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    if to_date < from_date or (to_date - from_date).days >= 90:
        raise HTTPException(status_code=422, detail="Choose an ordered date range of at most 90 days")
    building_id, unit_id = resolve_scope(session, user, building_id)
    start = datetime.combine(from_date, time.min, IST)
    end = datetime.combine(to_date + timedelta(days=1), time.min, IST)
    resident_id = user.id if user.role == "resident" else None
    readings = scoped_readings(
        session, building_id, start, end - timedelta(microseconds=1),
        meter_type=meter_type, unit_id=unit_id, resident_id=resident_id,
    )
    meter_ids = {reading.meter_id for reading, _ in readings}
    details = {}
    if meter_ids:
        details = {
            meter_id: (building, floor, unit, wing, label)
            for meter_id, building, floor, unit, wing, label in session.execute(
                select(Meter.id, Building.name, Floor.label, Unit.name, Unit.wing, Meter.label)
                .join(Unit, Meter.unit_id == Unit.id)
                .join(Floor, Unit.floor_id == Floor.id)
                .join(Building, Floor.building_id == Building.id)
                .where(Meter.id.in_(meter_ids))
            )
        }
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(HEADERS)
    for reading, resource in sorted(readings, key=lambda row: (row[0].timestamp_utc, row[0].id)):
        timestamp = reading.timestamp_utc
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        building, floor, unit, wing, label = details[reading.meter_id]
        writer.writerow((
            timestamp.astimezone(IST).isoformat(),
            safe_text(building), safe_text(floor), safe_text(unit), safe_text(wing),
            reading.meter_id, safe_text(label), resource, reading.value,
            "kWh" if resource == "electricity" else "litres", reading.source,
        ))
    filename = f"sparkwatch-readings-{from_date}-{to_date}.csv"
    return Response(
        content=output.getvalue(), media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
