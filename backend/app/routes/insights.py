"""Read-only analytics calculated from stored, scoped readings."""

from collections import defaultdict
from datetime import date, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from analytics.forecast import forecast_usage
from app.database import get_session
from app.models import Meter, Reading, User
from app.schemas import ForecastPublic
from app.security import current_user, require_meter

router = APIRouter(prefix="/api/v1/insights", tags=["insights"])
IST = ZoneInfo("Asia/Kolkata")


@router.get("/forecast", response_model=ForecastPublic)
def meter_forecast(
    meter_id: int = Query(gt=0),
    horizon_days: int = Query(default=7, ge=1, le=30),
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    require_meter(session, user, meter_id)
    meter = session.get(Meter, meter_id)
    readings = session.scalars(
        select(Reading).where(Reading.meter_id == meter_id)
    ).all()
    if not readings:
        raise HTTPException(status_code=422, detail="Meter has no readings to forecast")

    daily_usage: dict[date, float] = defaultdict(float)
    for reading in readings:
        timestamp = reading.timestamp_utc
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        local_date = timestamp.astimezone(IST).date()
        daily_usage[local_date] += reading.value

    history = [
        {"date": day.isoformat(), "usage": usage}
        for day, usage in sorted(daily_usage.items())
    ]
    forecast = forecast_usage(history, days=horizon_days)
    return {
        "meter_id": meter_id,
        "meter_type": meter.meter_type,
        "unit": "kWh" if meter.meter_type == "electricity" else "litres",
        "history_start": history[0]["date"],
        "history_end": history[-1]["date"],
        **forecast,
    }
