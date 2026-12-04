"""Meter inventory and latest-reading freshness."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Floor, Meter, Reading, Unit, User
from app.schemas import MeterAssignment, MeterCreate, MeterPublic
from app.security import current_user, require_admin, require_building, resolve_scope

router = APIRouter(prefix="/api/v1/meters", tags=["meters"])
RECENT_WINDOW = timedelta(hours=2)


@router.get("", response_model=list[MeterPublic])
def list_meters(
    building_id: int | None = None,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    building_id, unit_id = resolve_scope(session, user, building_id)
    statement = select(Meter).join(Unit).join(Floor)
    if building_id is not None:
        statement = statement.where(Floor.building_id == building_id)
    if unit_id is not None:
        statement = statement.where(Unit.id == unit_id)
    if user.role == "resident":
        statement = statement.where(
            or_(Meter.assigned_user_id.is_(None), Meter.assigned_user_id == user.id)
        )
    meters = session.scalars(statement.order_by(Meter.id)).all()
    if not meters:
        return []
    now = datetime.now(timezone.utc)
    latest = dict(session.execute(
        select(Reading.meter_id, func.max(Reading.timestamp_utc))
        .where(Reading.meter_id.in_([meter.id for meter in meters]))
        .where(Reading.timestamp_utc <= now)
        .group_by(Reading.meter_id)
    ).all())
    result = []
    for meter in meters:
        timestamp = latest.get(meter.id)
        if timestamp is not None and timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        status = (
            "inactive" if not meter.active else
            "no_data" if timestamp is None else
            "recent" if now - timestamp <= RECENT_WINDOW else "stale"
        )
        result.append({
            "id": meter.id, "unit_id": meter.unit_id, "meter_type": meter.meter_type,
            "label": meter.label, "active": meter.active,
            "assigned_user_id": meter.assigned_user_id,
            "last_reading_utc": timestamp, "reporting_status": status,
        })
    return result


@router.post("", response_model=MeterPublic, status_code=201)
def create_meter(
    data: MeterCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    if session.get(Unit, data.unit_id) is None:
        raise HTTPException(status_code=404, detail="Unit not found")
    meter = Meter(unit_id=data.unit_id, meter_type=data.meter_type, label=data.label)
    session.add(meter)
    session.commit()
    session.refresh(meter)
    return meter


@router.patch("/{meter_id}/assignment", response_model=MeterPublic)
def assign_meter(
    meter_id: int,
    data: MeterAssignment,
    session: Session = Depends(get_session),
    actor: User = Depends(current_user),
):
    if actor.role not in {"admin", "manager"}:
        raise HTTPException(status_code=403, detail="Manager or admin role required")
    meter = session.get(Meter, meter_id)
    if meter is None:
        raise HTTPException(status_code=404, detail="Meter not found")
    unit = session.get(Unit, meter.unit_id)
    floor = session.get(Floor, unit.floor_id)
    require_building(session, actor, floor.building_id)

    if data.user_id is not None:
        resident = session.get(User, data.user_id)
        if resident is None or resident.role != "resident":
            raise HTTPException(status_code=422, detail="Choose an existing resident")
        if resident.unit_id != meter.unit_id:
            raise HTTPException(status_code=422, detail="Resident must belong to the meter's unit")

    meter.assigned_user_id = data.user_id
    session.commit()
    session.refresh(meter)
    return meter
