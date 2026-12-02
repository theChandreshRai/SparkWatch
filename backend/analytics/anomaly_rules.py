
"""
SparkWatch: Anomaly Detection Engine

Supported detection methods:
1. Threshold detection
2. Rolling Z-score
3. Nighttime consumption
4. Persistent water flow (possible leak)

All readings represent interval usage, not cumulative meter values.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from statistics import mean, pstdev
from collections import defaultdict

from .contracts import DEFAULT_ANOMALY_CONFIG


def _validate_readings(readings):
    """Validate reading structure and numeric usage values."""

    for reading in readings:
        if reading.get("meter_type") not in {"electricity", "water"}:
            raise ValueError("Invalid meter_type.")

        if "meter_id" not in reading or "value" not in reading:
            raise ValueError("meter_id and value are required.")

        value = reading["value"]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Reading value must be numeric.")

        if value < 0 or not float("-inf") < value < float("inf"):
            raise ValueError("Reading value must be finite and nonnegative.")


def _make_anomaly(reading, rule, message, severity="high", **extra):
    """Build a consistent anomaly response."""

    result = {
        "meter_id": reading["meter_id"],
        "meter_type": reading["meter_type"],
        "value": float(reading["value"]),
        "rule": rule,
        "severity": severity,
        "message": message,
    }

    for key in ("reading_id", "timestamp_utc"):
        if key in reading:
            result[key] = reading[key]

    result.update(extra)

    return result


def detect_threshold_anomalies(readings, thresholds):
    """
    Flag readings exceeding configured absolute thresholds.

    thresholds example:
    {"electricity": 30, "water": 500}
    """

    _validate_readings(readings)
    anomalies = []

    for reading in readings:
        meter_type = reading["meter_type"]

        if meter_type not in thresholds:
            continue

        threshold = thresholds[meter_type]

        if reading["value"] > threshold:
            anomalies.append(
                _make_anomaly(
                    reading,
                    "threshold_exceeded",
                    f"Unusually high {meter_type} consumption detected.",
                    threshold=float(threshold),
                )
            )

    return anomalies


def detect_rolling_zscore(readings, config=None):
    """
    Detect unusual readings using only preceding observations.

    The current reading is never included in its own baseline.
    Readings should be supplied in chronological order.
    """

    config = config or {}

    window = config.get("window", 24)
    min_periods = config.get("min_periods", 5)
    limit = config.get("threshold", 3.0)

    if window < 1 or min_periods < 2 or min_periods > window:
        raise ValueError("Invalid rolling Z-score window configuration.")

    if limit <= 0:
        raise ValueError("Z-score threshold must be positive.")

    _validate_readings(readings)

    grouped = defaultdict(list)

    for reading in readings:
        grouped[(reading["meter_id"], reading["meter_type"])].append(reading)

    anomalies = []

    for meter_readings in grouped.values():
        history = []

        for reading in meter_readings:
            value = float(reading["value"])
            previous = history[-window:]

            if len(previous) >= min_periods:
                baseline_mean = mean(previous)
                baseline_std = pstdev(previous)

                if baseline_std > 0:
                    z_score = (value - baseline_mean) / baseline_std

                    if abs(z_score) >= limit:
                        anomalies.append(
                            _make_anomaly(
                                reading,
                                "rolling_zscore",
                                "Consumption differs significantly from its recent baseline.",
                                severity="high",
                                z_score=round(z_score, 3),
                            )
                        )

            history.append(value)

    return anomalies


def detect_night_usage(readings, config=None, timezone_name="Asia/Kolkata"):
    """
    Detect unusually high consumption during configured night hours.

    Timestamps are stored in UTC and converted to the campus timezone.
    """

    config = config or {}

    start_hour = config.get("start_hour", 0)
    end_hour = config.get("end_hour", 5)
    thresholds = config.get(
        "thresholds",
        {"electricity": 15.0, "water": 100.0},
    )

    if not (0 <= start_hour <= 23 and 0 <= end_hour <= 24):
        raise ValueError("Invalid nighttime hour configuration.")

    if start_hour == end_hour:
        raise ValueError("Nighttime start and end hours cannot be equal.")

    _validate_readings(readings)

    local_zone = ZoneInfo(timezone_name)
    anomalies = []

    for reading in readings:
        timestamp = reading.get("timestamp_utc")

        if not timestamp:
            continue

        try:
            parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))

            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)

            local_time = parsed.astimezone(local_zone)

        except (ValueError, TypeError):
            raise ValueError("Invalid ISO-8601 timestamp.")

        hour = local_time.hour

        is_night = (
            start_hour <= hour < end_hour
            if start_hour < end_hour
            else hour >= start_hour or hour < end_hour
        )

        meter_type = reading["meter_type"]

        if is_night and meter_type in thresholds:
            threshold = thresholds[meter_type]

            if reading["value"] > threshold:
                anomalies.append(
                    _make_anomaly(
                        reading,
                        "night_usage",
                        f"Unusually high {meter_type} consumption during night hours.",
                        threshold=float(threshold),
                    )
                )

    return anomalies


def detect_persistent_water_flow(readings, config=None):
    """
    Detect consecutive high water usage readings.

    This identifies a possible leak, not a confirmed leak.

    Readings must be in chronological order.
    """

    config = config or {}

    threshold = config.get("threshold", 20.0)
    min_consecutive = config.get("min_consecutive", 6)

    if threshold < 0 or min_consecutive < 2:
        raise ValueError("Invalid water leak configuration.")

    _validate_readings(readings)

    grouped = defaultdict(list)

    for reading in readings:
        if reading["meter_type"] == "water":
            grouped[reading["meter_id"]].append(reading)

    anomalies = []

    for meter_readings in grouped.values():
        streak = []

        for reading in meter_readings:
            if reading["value"] >= threshold:
                streak.append(reading)
            else:
                streak = []

            if len(streak) == min_consecutive:
                anomalies.append(
                    _make_anomaly(
                        reading,
                        "possible_water_leak",
                        "Persistent water flow detected. Possible leak; inspection recommended.",
                        severity="high",
                        consecutive_readings=len(streak),
                    )
                )

    return anomalies


def detect_anomalies(readings, config=None):
    """
    Run all configured anomaly detection methods.

    Returns a combined list of anomaly dictionaries.
    """

    config = config or DEFAULT_ANOMALY_CONFIG

    _validate_readings(readings)

    timezone_name = config.get("timezone", "Asia/Kolkata")

    anomalies = []

    anomalies.extend(
        detect_threshold_anomalies(
            readings,
            config.get("thresholds", {}),
        )
    )

    anomalies.extend(
        detect_rolling_zscore(
            readings,
            config.get("zscore", {}),
        )
    )

    anomalies.extend(
        detect_night_usage(
            readings,
            config.get("night_usage", {}),
            timezone_name,
        )
    )

    anomalies.extend(
        detect_persistent_water_flow(
            readings,
            config.get("water_leak", {}),
        )
    )

    return anomalies
