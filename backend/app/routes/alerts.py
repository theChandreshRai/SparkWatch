"""Stored anomaly alerts visible within the caller's building or unit."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Alert, Floor, Meter, Reading, Unit, User
from app.schemas import AlertPublic
from app.security import current_user, resolve_scope

router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertPublic])
def list_alerts(
    status: Literal["new", "acknowledged", "resolved"] | None = None,
    limit: int = Query(default=100, ge=1, le=100),
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    building_id, unit_id = resolve_scope(session, user, None)
    statement = (
        select(Alert, Reading.timestamp_utc)
        .outerjoin(Reading, Alert.reading_id == Reading.id)
        .join(Meter, Alert.meter_id == Meter.id)
        .join(Unit, Meter.unit_id == Unit.id)
        .join(Floor, Unit.floor_id == Floor.id)
    )
    if building_id is not None:
        statement = statement.where(Floor.building_id == building_id)
    if unit_id is not None:
        statement = statement.where(Unit.id == unit_id)
    if user.role == "resident":
        statement = statement.where(
            or_(Meter.assigned_user_id.is_(None), Meter.assigned_user_id == user.id)
        )
    if status is not None:
        statement = statement.where(Alert.status == status)
    statement = statement.order_by(
        func.coalesce(Reading.timestamp_utc, Alert.created_at).desc(), Alert.id.desc()
    ).limit(limit)
    return [
        {
            "id": alert.id,
            "meter_id": alert.meter_id,
            "reading_id": alert.reading_id,
            "rule": alert.rule,
            "severity": alert.severity,
            "message": alert.message,
            "created_at": alert.created_at,
            "reading_timestamp_utc": timestamp,
            "status": alert.status,
        }
        for alert, timestamp in session.execute(statement)
    ]
