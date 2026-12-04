"""Building savings goals and progress from stored interval readings."""

from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Building, Floor, Meter, Reading, Target, Unit, User
from app.schemas import TargetCreate, TargetPublic
from app.security import current_user, require_building, resolve_scope

router = APIRouter(prefix="/api/v1/targets", tags=["targets"])
IST = ZoneInfo("Asia/Kolkata")


def require_staff(user: User) -> None:
    if user.role not in {"admin", "manager"}:
        raise HTTPException(status_code=403, detail="Manager or admin role required")


def target_data(session: Session, target: Target) -> dict:
    start = datetime.combine(target.period_start, time.min, tzinfo=IST).astimezone(timezone.utc)
    end = datetime.combine(target.period_end + timedelta(days=1), time.min, tzinfo=IST).astimezone(timezone.utc)
    now = datetime.now(timezone.utc)
    usage, count = session.execute(
        select(func.coalesce(func.sum(Reading.value), 0.0), func.count(Reading.id))
        .join(Meter, Reading.meter_id == Meter.id)
        .join(Unit, Meter.unit_id == Unit.id)
        .join(Floor, Unit.floor_id == Floor.id)
        .where(
            Floor.building_id == target.building_id,
            Meter.meter_type == target.meter_type,
            Reading.timestamp_utc >= start,
            Reading.timestamp_utc < min(end, now),
        )
    ).one()
    if count == 0:
        status = "no_data"
    elif usage > target.target_usage:
        status = "exceeded"
    elif now >= end:
        status = "met"
    else:
        status = "in_progress"
    return {
        "id": target.id,
        "building_id": target.building_id,
        "meter_type": target.meter_type,
        "period_start": target.period_start,
        "period_end": target.period_end,
        "target_usage": target.target_usage,
        "created_by": target.created_by,
        "created_at": target.created_at,
        "actual_usage": usage,
        "reading_count": count,
        "progress_percent": round(usage / target.target_usage * 100, 1),
        "status": status,
    }


@router.get("", response_model=list[TargetPublic])
def list_targets(
    building_id: int | None = Query(default=None, gt=0),
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    require_staff(user)
    building_id, _ = resolve_scope(session, user, building_id)
    statement = select(Target)
    if building_id is not None:
        statement = statement.where(Target.building_id == building_id)
    rows = session.scalars(statement.order_by(Target.period_start.desc(), Target.id.desc())).all()
    return [target_data(session, row) for row in rows]


@router.post("", response_model=TargetPublic, status_code=201)
def create_target(
    data: TargetCreate,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    require_staff(user)
    if session.get(Building, data.building_id) is None:
        raise HTTPException(status_code=404, detail="Building not found")
    require_building(session, user, data.building_id)
    if data.period_end < data.period_start:
        raise HTTPException(status_code=422, detail="period_end must be on or after period_start")
    target = Target(**data.model_dump(), created_by=user.id)
    session.add(target)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Target already exists for this period") from exc
    session.refresh(target)
    return target_data(session, target)
