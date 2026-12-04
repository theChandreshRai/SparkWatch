"""Store each reading and any detected alerts in one transaction."""

from datetime import timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from analytics.anomaly_rules import detect_anomalies
from analytics.contracts import DEFAULT_ANOMALY_CONFIG
from app.models import Alert, Meter, Reading
from app.schemas import ReadingCreate


class MeterUnavailable(Exception):
    pass


class DuplicateReading(Exception):
    pass


DEMO_ANOMALY_CONFIG = {
    **DEFAULT_ANOMALY_CONFIG,
    "thresholds": {**DEFAULT_ANOMALY_CONFIG["thresholds"], "electricity": 12.0},
    "zscore": {**DEFAULT_ANOMALY_CONFIG["zscore"], "min_periods": 12},
}


def anomaly_input(reading: Reading, meter_type: str) -> dict:
    timestamp = reading.timestamp_utc
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return {
        "reading_id": reading.id,
        "meter_id": reading.meter_id,
        "meter_type": meter_type,
        "timestamp_utc": timestamp.astimezone(timezone.utc).isoformat(),
        "value": reading.value,
    }


def ingest_reading(
    session: Session, data: ReadingCreate, alert_events: list[dict] | None = None
) -> Reading:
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
    emitted = []
    try:
        session.flush()
        prior = session.scalars(
            select(Reading)
            .where(
                Reading.meter_id == meter.id,
                Reading.timestamp_utc < reading.timestamp_utc,
            )
            .order_by(Reading.timestamp_utc.desc())
            .limit(24)
        ).all()
        inputs = [anomaly_input(row, meter.meter_type) for row in reversed(prior)]
        inputs.append(anomaly_input(reading, meter.meter_type))
        for anomaly in detect_anomalies(inputs, DEMO_ANOMALY_CONFIG):
            if anomaly["reading_id"] == reading.id:
                if anomaly["rule"] == "rolling_zscore" and anomaly["z_score"] <= 0:
                    continue
                # Moderate relative spikes need review; very large spikes are urgent.
                severity = anomaly["severity"]
                if anomaly["rule"] == "rolling_zscore" and anomaly["z_score"] < 5:
                    severity = "medium"
                session.add(
                    Alert(
                        meter_id=meter.id,
                        reading_id=reading.id,
                        rule=anomaly["rule"],
                        severity=severity,
                        message=anomaly["message"],
                    )
                )
                if severity == "high":
                    emitted.append({
                        "meter_id": meter.id,
                        "meter_type": meter.meter_type,
                        "timestamp_utc": reading.timestamp_utc,
                        "value": reading.value,
                        "rule": anomaly["rule"],
                    })
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise DuplicateReading("Reading already exists for this meter and time") from exc
    session.refresh(reading)
    if alert_events is not None:
        alert_events.extend(emitted)
    return reading
