"""Meter inventory."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Floor, Meter, Unit, User
from app.schemas import MeterCreate, MeterPublic
from app.security import current_user, require_admin, resolve_scope

router = APIRouter(prefix="/api/v1/meters", tags=["meters"])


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
    return session.scalars(statement.order_by(Meter.id)).all()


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
