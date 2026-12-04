"""Manual entry, CSV upload, and reading history."""

import csv
import io
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile
from pydantic import AwareDatetime, ValidationError
from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Floor, Meter, Reading, Unit, User
from app.schemas import ReadingCreate, ReadingPublic, UploadResult
from app.security import current_user, require_meter, resolve_scope
from app.services.ingestion import DuplicateReading, MeterUnavailable, ingest_reading
from app.services.alert_email import queue_high_alert_emails

router = APIRouter(prefix="/api/v1/readings", tags=["readings"])
CSV_COLUMNS = {"meter_id", "timestamp_utc", "value", "source"}
MAX_CSV_BYTES = 2_000_000


def reading_data(row: Reading) -> dict:
    timestamp = row.timestamp_utc
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return {
        "id": row.id,
        "meter_id": row.meter_id,
        "timestamp_utc": timestamp.astimezone(timezone.utc),
        "value": row.value,
        "source": row.source,
    }


@router.post("", response_model=ReadingPublic, status_code=201)
def create_reading(
    data: ReadingCreate,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    require_meter(session, user, data.meter_id)
    try:
        events: list[dict] = []
        result = ingest_reading(session, data, events)
        queue_high_alert_emails(background_tasks, session, events)
        return reading_data(result)
    except MeterUnavailable as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except DuplicateReading as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("", response_model=list[ReadingPublic])
def list_readings(
    meter_id: int | None = Query(default=None, gt=0),
    from_: AwareDatetime | None = Query(default=None, alias="from"),
    to: AwareDatetime | None = None,
    limit: int = Query(default=1000, ge=1, le=1000),
    order: Literal["asc", "desc"] = "asc",
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    if from_ is not None and to is not None and from_ > to:
        raise HTTPException(status_code=422, detail="from must be before to")
    building_id, unit_id = resolve_scope(session, user, None)
    statement = select(Reading).join(Meter).join(Unit).join(Floor)
    if building_id is not None:
        statement = statement.where(Floor.building_id == building_id)
    if unit_id is not None:
        statement = statement.where(Unit.id == unit_id)
    if user.role == "resident":
        statement = statement.where(
            or_(Meter.assigned_user_id.is_(None), Meter.assigned_user_id == user.id)
        )
    if meter_id is not None:
        statement = statement.where(Reading.meter_id == meter_id)
    if from_ is not None:
        statement = statement.where(Reading.timestamp_utc >= from_.astimezone(timezone.utc))
    if to is not None:
        statement = statement.where(Reading.timestamp_utc <= to.astimezone(timezone.utc))
    if order == "desc":
        statement = statement.order_by(desc(Reading.timestamp_utc), desc(Reading.id))
    else:
        statement = statement.order_by(Reading.timestamp_utc, Reading.id)
    rows = session.scalars(statement.limit(limit)).all()
    return [reading_data(row) for row in rows]


@router.post("/upload", response_model=UploadResult)
async def upload_readings(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    if user.role == "resident":
        raise HTTPException(status_code=403, detail="Manager or admin role required")
    if file.content_type not in {"text/csv", "application/csv", "application/vnd.ms-excel", "application/octet-stream"}:
        raise HTTPException(status_code=415, detail="Upload a CSV file")
    raw = await file.read(MAX_CSV_BYTES + 1)
    if len(raw) > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="CSV file exceeds 2 MB")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=422, detail="CSV must use UTF-8 encoding") from exc

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or set(reader.fieldnames) != CSV_COLUMNS:
        raise HTTPException(
            status_code=422,
            detail="CSV headers must be meter_id,timestamp_utc,value,source",
        )

    accepted = 0
    errors: list[dict[str, int | str]] = []
    events: list[dict] = []
    for line, row in enumerate(reader, start=2):
        try:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("CSV row has the wrong number of columns")
            data = ReadingCreate.model_validate(row)
            require_meter(session, user, data.meter_id)
            ingest_reading(session, data, events)
            accepted += 1
        except (ValidationError, ValueError, MeterUnavailable, DuplicateReading, HTTPException) as exc:
            errors.append({"line": line, "error": str(exc)})
    queue_high_alert_emails(background_tasks, session, events)
    return {"accepted": accepted, "rejected": len(errors), "errors": errors}
