"""Illustrative carbon estimate and wing comparison from stored readings."""

from collections import defaultdict
from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from analytics.carbon import estimate_carbon
from analytics.leaderboard import generate_leaderboard
from app.database import get_session
from app.models import Building, Floor, Meter, Reading, Unit, User
from app.routes.dashboard import check_dates, scoped_readings
from app.schemas import CarbonPublic, LeaderboardPublic
from app.security import current_user, require_building, resolve_scope

router = APIRouter(prefix="/api/v1/sustainability", tags=["sustainability"])

# Demonstration assumptions only; these are not official campus emission factors.
DEMO_ELECTRICITY_FACTOR = 0.7  # kg CO2e per kWh
DEMO_WATER_FACTOR = 0.001  # kg CO2e per litre
DEMO_GRADE_THRESHOLDS = {"A": 10.0, "B": 25.0, "C": 50.0, "D": 100.0, "E": None}


@router.get("/carbon", response_model=CarbonPublic)
def carbon_estimate(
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
    rows = scoped_readings(
        session, building_id, from_, to, unit_id=unit_id, resident_id=resident_id
    )
    for reading, meter_type in rows:
        totals[meter_type] += reading.value
    estimate = estimate_carbon(
        totals["electricity"], totals["water"],
        DEMO_ELECTRICITY_FACTOR, DEMO_WATER_FACTOR, DEMO_GRADE_THRESHOLDS,
    )
    return {
        "building_id": building_id,
        "reading_count": len(rows),
        "from": from_,
        "to": to,
        "illustrative_only": True,
        **estimate,
    }


@router.get("/leaderboard", response_model=LeaderboardPublic)
def wing_leaderboard(
    building_id: int = Query(gt=0),
    from_: AwareDatetime | None = Query(default=None, alias="from"),
    to: AwareDatetime | None = None,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    if user.role not in {"admin", "manager"}:
        raise HTTPException(status_code=403, detail="Manager or admin role required")
    if session.get(Building, building_id) is None:
        raise HTTPException(status_code=404, detail="Building not found")
    require_building(session, user, building_id)
    check_dates(from_, to)

    units = session.scalars(
        select(Unit).join(Floor).where(Floor.building_id == building_id)
    ).all()
    wing_by_unit = {unit.id: (unit.wing or "Unassigned wing").strip() or "Unassigned wing" for unit in units}
    occupants = defaultdict(int)
    for wing in wing_by_unit.values():
        occupants[wing] += 0
    for unit_id, count in session.execute(
        select(User.unit_id, func.count(User.id))
        .where(User.role == "resident", User.unit_id.is_not(None))
        .group_by(User.unit_id)
    ):
        if unit_id in wing_by_unit:
            occupants[wing_by_unit[unit_id]] += count

    usage = defaultdict(lambda: {"electricity": 0.0, "water": 0.0})
    seen_types = defaultdict(set)
    statement = (
        select(Reading, Meter.meter_type, Unit.wing)
        .join(Meter, Reading.meter_id == Meter.id)
        .join(Unit, Meter.unit_id == Unit.id)
        .join(Floor, Unit.floor_id == Floor.id)
        .where(Floor.building_id == building_id)
    )
    if from_ is not None:
        statement = statement.where(Reading.timestamp_utc >= from_.astimezone(timezone.utc))
    if to is not None:
        statement = statement.where(Reading.timestamp_utc <= to.astimezone(timezone.utc))
    for reading, meter_type, raw_wing in session.execute(statement):
        wing = (raw_wing or "Unassigned wing").strip() or "Unassigned wing"
        usage[wing][meter_type] += reading.value
        seen_types[wing].add(meter_type)

    eligible = [
        {
            "name": wing,
            "occupants": count,
            "electricity_kwh": usage[wing]["electricity"],
            "water_litres": usage[wing]["water"],
        }
        for wing, count in occupants.items()
        if count > 0 and seen_types[wing] == {"electricity", "water"}
    ]
    return {
        "building_id": building_id,
        "from": from_,
        "to": to,
        "rankings": generate_leaderboard(eligible) if eligible else [],
        "excluded_wings": len(occupants) - len(eligible),
        "method": "Combined electricity and water usage per resident; lower ranks better",
    }
