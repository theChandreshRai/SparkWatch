"""Read-only analytics calculated from stored, scoped readings."""

import logging
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from analytics.ai_insights import generate_insights
from analytics.billing import estimate_bill
from analytics.forecast import forecast_usage
from app.database import get_session
from app.models import Alert, Building, Floor, Meter, Reading, Unit, User
from app.routes.dashboard import scoped_readings
from app.schemas import (
    BillEstimateInput, BillEstimatePublic, ForecastPublic, RecommendationRequest,
    RecommendationsPublic, RuleInsightsPublic,
)
from app.security import current_user, require_meter, resolve_scope
from app.services.gemini_recommendations import generate_gemini_recommendations

router = APIRouter(prefix="/api/v1/insights", tags=["insights"])
IST = ZoneInfo("Asia/Kolkata")
logger = logging.getLogger(__name__)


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


@router.post("/bill-estimate", response_model=BillEstimatePublic)
def bill_estimate(
    data: BillEstimateInput,
    _: User = Depends(current_user),
):
    unit = "kWh" if data.meter_type == "electricity" else "litres"
    try:
        estimate = estimate_bill(
            data.usage,
            [slab.model_dump() for slab in data.slabs],
            fixed_charge=data.fixed_charge,
            unit=unit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"meter_type": data.meter_type, "currency": "INR", **estimate}


def collect_insight_facts(session: Session, user: User, building_id: int | None, period_days: int) -> dict:
    """Calculate usage and alert facts once using the caller's database scope."""
    building_id, unit_id = resolve_scope(session, user, building_id)
    now = datetime.now(timezone.utc)
    current_start = now - timedelta(days=period_days)
    previous_start = current_start - timedelta(days=period_days)
    totals = {
        "current": {"electricity": 0.0, "water": 0.0},
        "previous": {"electricity": 0.0, "water": 0.0},
    }
    counts = {"current": 0, "previous": 0}
    resident_id = user.id if user.role == "resident" else None
    for reading, meter_type in scoped_readings(
        session, building_id, previous_start, now, unit_id=unit_id, resident_id=resident_id
    ):
        timestamp = reading.timestamp_utc
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        period = "current" if timestamp >= current_start else "previous"
        totals[period][meter_type] += reading.value
        counts[period] += 1

    alert_query = (
        select(Alert.rule, func.count(Alert.id))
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
    alert_rules = dict(session.execute(alert_query.group_by(Alert.rule)).all())
    active_alerts = sum(alert_rules.values())
    summary = {
        "electricity_kwh": totals["current"]["electricity"],
        "previous_electricity_kwh": totals["previous"]["electricity"],
        "water_litres": totals["current"]["water"],
        "previous_water_litres": totals["previous"]["water"],
        "active_alerts": active_alerts,
    }
    return {
        "period_start": current_start,
        "period_end": now,
        "summary": summary,
        "current_reading_count": counts["current"],
        "previous_reading_count": counts["previous"],
        "alert_rules": alert_rules,
        "building_id": building_id,
    }


@router.get("/rules", response_model=RuleInsightsPublic)
def rule_insights(
    building_id: int | None = Query(default=None, gt=0),
    period_days: int = Query(default=7, ge=1, le=90),
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    facts = collect_insight_facts(session, user, building_id, period_days)
    return {
        "period_start": facts["period_start"],
        "period_end": facts["period_end"],
        "summary": facts["summary"],
        "insights": generate_insights(facts["summary"]),
    }


@router.post("/recommendations", response_model=RecommendationsPublic)
def recommendations(
    data: RecommendationRequest,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    facts = collect_insight_facts(session, user, data.building_id, data.period_days)
    if facts["building_id"] is not None:
        building = session.get(Building, facts["building_id"])
        scope = building.name if building else "Assigned building"
    else:
        scope = "All campus buildings"
    if user.role == "resident":
        scope = "Your permitted meters"

    response = {
        "period_start": facts["period_start"],
        "period_end": facts["period_end"],
        "period_days": data.period_days,
        "scope": scope,
        "summary": facts["summary"],
        "current_reading_count": facts["current_reading_count"],
        "previous_reading_count": facts["previous_reading_count"],
        "alert_rules": facts["alert_rules"],
    }
    if not facts["current_reading_count"] and not facts["previous_reading_count"] and not facts["alert_rules"]:
        return {
            **response,
            "source": "rules",
            "notice": "No readings or active alerts are available in this scope yet.",
            "recommendations": [{
                "title": "Add readings first",
                "action": "Add or import meter readings, then generate recommendations again.",
            }],
        }

    provider_facts = {
        "current_period_days": data.period_days,
        "current_reading_count": facts["current_reading_count"],
        "previous_reading_count": facts["previous_reading_count"],
        "summary": facts["summary"],
        "active_alert_rules": facts["alert_rules"],
        "data_source": "stored demo or manually entered interval readings",
    }
    if os.environ.get("GEMINI_API_KEY", "").strip():
        try:
            return {
                **response,
                "source": "gemini",
                "notice": None,
                "recommendations": generate_gemini_recommendations(provider_facts),
            }
        except Exception:
            logger.warning("Gemini recommendations unavailable; using rule-based fallback")
            notice = "Gemini is unavailable right now. Showing rule-based guidance instead."
    else:
        notice = "Gemini is not configured. Showing rule-based guidance instead."

    rule_items = generate_insights(facts["summary"])
    return {
        **response,
        "source": "rules",
        "notice": notice,
        "recommendations": [
            {"title": item["title"], "action": item["message"]}
            for item in rule_items[:3]
        ],
    }
