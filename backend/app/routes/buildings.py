"""Building, floor, and unit inventory."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Building, Floor, Unit, User
from app.security import current_user, require_admin, require_building, resolve_scope
from app.schemas import (
    BuildingCreate,
    BuildingPublic,
    FloorCreate,
    FloorPublic,
    UnitCreate,
    UnitPublic,
)

router = APIRouter(prefix="/api/v1", tags=["inventory"])


@router.get("/buildings", response_model=list[BuildingPublic])
def list_buildings(
    session: Session = Depends(get_session), user: User = Depends(current_user)
):
    building_id, _ = resolve_scope(session, user, None)
    statement = select(Building)
    if building_id is not None:
        statement = statement.where(Building.id == building_id)
    return session.scalars(statement.order_by(Building.id)).all()


@router.get("/buildings/{building_id}", response_model=BuildingPublic)
def get_building(
    building_id: int,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    building = session.get(Building, building_id)
    if building is None:
        raise HTTPException(status_code=404, detail="Building not found")
    require_building(session, user, building_id)
    return building


@router.post("/buildings", response_model=BuildingPublic, status_code=201)
def create_building(
    data: BuildingCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    building = Building(name=data.name)
    session.add(building)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Building name already exists") from exc
    session.refresh(building)
    return building


@router.get("/floors", response_model=list[FloorPublic])
def list_floors(
    building_id: int | None = None,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    building_id, _ = resolve_scope(session, user, building_id)
    statement = select(Floor)
    if building_id is not None:
        statement = statement.where(Floor.building_id == building_id)
    return session.scalars(statement.order_by(Floor.id)).all()


@router.post("/floors", response_model=FloorPublic, status_code=201)
def create_floor(
    data: FloorCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    if session.get(Building, data.building_id) is None:
        raise HTTPException(status_code=404, detail="Building not found")
    floor = Floor(building_id=data.building_id, label=data.label)
    session.add(floor)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Floor label already exists in this building") from exc
    session.refresh(floor)
    return floor


@router.get("/units", response_model=list[UnitPublic])
def list_units(
    floor_id: int | None = None,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    building_id, unit_id = resolve_scope(session, user, None)
    statement = select(Unit).join(Floor)
    if building_id is not None:
        statement = statement.where(Floor.building_id == building_id)
    if unit_id is not None:
        statement = statement.where(Unit.id == unit_id)
    if floor_id is not None:
        statement = statement.where(Unit.floor_id == floor_id)
    return session.scalars(statement.order_by(Unit.id)).all()


@router.post("/units", response_model=UnitPublic, status_code=201)
def create_unit(
    data: UnitCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    if session.get(Floor, data.floor_id) is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    unit = Unit(floor_id=data.floor_id, name=data.name, wing=data.wing)
    session.add(unit)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Unit name already exists on this floor") from exc
    session.refresh(unit)
    return unit
