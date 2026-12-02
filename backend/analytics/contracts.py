
"""
SparkWatch Analytics Contracts

Canonical input:
- One dictionary per meter reading.
- value means usage during the interval.
- Electricity is measured in kWh.
- Water is measured in litres.
- Timestamps are ISO-8601 strings.
"""

from typing import Any, TypedDict


class Reading(TypedDict, total=False):
    reading_id: int
    meter_id: int
    meter_type: str
    timestamp_utc: str
    value: float
    source: str


class Anomaly(TypedDict, total=False):
    reading_id: int
    meter_id: int
    meter_type: str
    timestamp_utc: str
    value: float
    rule: str
    severity: str
    message: str
    threshold: float
    z_score: float


# Example configuration shared by analytics functions.
DEFAULT_ANOMALY_CONFIG: dict[str, Any] = {
    "thresholds": {
        "electricity": 30.0,
        "water": 500.0,
    },
    "zscore": {
        "window": 24,
        "min_periods": 5,
        "threshold": 3.0,
    },
    "night_usage": {
        "start_hour": 0,
        "end_hour": 5,
        "thresholds": {
            "electricity": 15.0,
            "water": 100.0,
        },
    },
    "water_leak": {
        "threshold": 20.0,
        "min_consecutive": 6,
    },
    "timezone": "Asia/Kolkata",
}
