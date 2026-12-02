"""One validation and storage path for manual and CSV readings."""

from datetime import timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Meter, Reading
from app.schemas import ReadingCreate


class MeterUnavailable(Exception):
    pass


class DuplicateReading(Exception):
    pass


def ingest_reading(session: Session, data: ReadingCreate) -> Reading:
    meter = session.get(Meter, data.meter_id)
    if meter is None or not meter.active:
        raise MeterUnavailable("Active meter not found")

    reading = Reading(
        meter_id=data.meter_id,
        timestamp_utc=data.timestamp_utc.astimezone(timezone.utc),
        value=data.value,
        source=data.source,
    )
    session.add(reading)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise DuplicateReading("Reading already exists for this meter and time") from exc
    session.refresh(reading)
    return reading
