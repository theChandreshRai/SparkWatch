
"""Optional Isolation Forest model for unusual meter readings."""

from math import isfinite, log1p

from sklearn.ensemble import IsolationForest


def detect_ml_anomalies(
    readings: list[dict],
    contamination: float = 0.05,
    min_samples: int = 20,
    random_state: int = 42,
) -> list[dict]:
    """
    Detect unusual readings separately for each meter.

    Expected input:
        [
            {
                "meter_id": 1,
                "meter_type": "electricity",
                "timestamp": "2026-12-01T10:00:00Z",
                "value": 12.5
            }
        ]

    The model learns each meter's usage distribution.
    Meters with insufficient history are skipped.

    Returns anomaly dictionaries. An empty list means no anomalies
    were detected, or there was insufficient history.
    """

    if not isinstance(readings, list):
        raise ValueError("readings must be a list")

    if isinstance(contamination, bool):
        raise ValueError("contamination must be greater than 0 and at most 0.5")

    try:
        contamination = float(contamination)
    except (TypeError, ValueError):
        raise ValueError("contamination must be a number")

    if not isfinite(contamination) or not 0 < contamination <= 0.5:
        raise ValueError("contamination must be greater than 0 and at most 0.5")

    if (
        not isinstance(min_samples, int)
        or isinstance(min_samples, bool)
        or min_samples < 2
    ):
        raise ValueError("min_samples must be an integer of at least 2")

    if (
        not isinstance(random_state, int)
        or isinstance(random_state, bool)
    ):
        raise ValueError("random_state must be an integer")

    grouped = {}

    for reading in readings:
        if not isinstance(reading, dict):
            raise ValueError("Each reading must be a dictionary")

        required = ("meter_id", "meter_type", "timestamp", "value")

        if any(key not in reading for key in required):
            raise ValueError("Each reading must contain meter_id, meter_type, timestamp and value")

        meter_id = reading["meter_id"]
        meter_type = reading["meter_type"]
        timestamp = reading["timestamp"]
        value = reading["value"]

        if meter_id is None or str(meter_id).strip() == "":
            raise ValueError("meter_id cannot be empty")

        if meter_type not in ("electricity", "water"):
            raise ValueError("meter_type must be electricity or water")

        if not isinstance(timestamp, str) or not timestamp.strip():
            raise ValueError("timestamp must be a non-empty string")

        if isinstance(value, bool):
            raise ValueError("Reading value must be finite and non-negative")

        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Reading value must be finite and non-negative")

        if not isfinite(value) or value < 0:
            raise ValueError("Reading value must be finite and non-negative")

        key = (meter_id, meter_type)
        grouped.setdefault(key, []).append({
            "meter_id": meter_id,
            "meter_type": meter_type,
            "timestamp": timestamp,
            "value": value,
        })

    anomalies = []

    for (meter_id, meter_type), meter_readings in grouped.items():
        if len(meter_readings) < min_samples:
            continue

        # Log transformation reduces the effect of highly skewed usage.
        features = [
            [log1p(reading["value"])]
            for reading in meter_readings
        ]

        model = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=random_state,
        )

        predictions = model.fit_predict(features)
        scores = model.decision_function(features)

        for reading, prediction, score in zip(
            meter_readings, predictions, scores
        ):
            if prediction == -1:
                anomalies.append({
                    "meter_id": meter_id,
                    "meter_type": meter_type,
                    "timestamp": reading["timestamp"],
                    "value": reading["value"],
                    "rule": "isolation_forest",
                    "severity": "warning",
                    "anomaly_score": round(float(-score), 6),
                    "message": (
                        "Usage pattern identified as unusual by "
                        "the Isolation Forest model."
                    ),
                })

    return anomalies
