
import pytest

from backend.analytics.anomaly_rules import (
    detect_threshold_anomalies,
    detect_rolling_zscore,
    detect_night_usage,
    detect_persistent_water_flow,
    detect_anomalies,
)


def test_threshold_detects_high_usage():
    readings = [
        {"meter_id": 1, "meter_type": "electricity", "value": 45}
    ]

    result = detect_threshold_anomalies(
        readings,
        {"electricity": 30}
    )

    assert len(result) == 1
    assert result[0]["rule"] == "threshold_exceeded"


def test_threshold_ignores_normal_usage():
    readings = [
        {"meter_id": 1, "meter_type": "electricity", "value": 20}
    ]

    result = detect_threshold_anomalies(
        readings,
        {"electricity": 30}
    )

    assert result == []


def test_rolling_zscore_detects_spike():
    readings = [
        {"meter_id": 1, "meter_type": "electricity", "value": v}
        for v in [9, 10, 11, 9, 10, 30]
    ]

    result = detect_rolling_zscore(
        readings,
        {"window": 5, "min_periods": 5, "threshold": 3}
    )

    assert len(result) == 1
    assert result[0]["rule"] == "rolling_zscore"


def test_night_usage_detects_high_consumption():
    readings = [
        {
            "meter_id": 1,
            "meter_type": "electricity",
            "value": 25,
            "timestamp_utc": "2026-12-02T20:00:00Z"
        }
    ]

    result = detect_night_usage(
        readings,
        {
            "start_hour": 0,
            "end_hour": 5,
            "thresholds": {"electricity": 15}
        }
    )

    assert len(result) == 1
    assert result[0]["rule"] == "night_usage"


def test_persistent_water_flow_detects_possible_leak():
    readings = [
        {
            "meter_id": 2,
            "meter_type": "water",
            "value": 25
        }
        for _ in range(6)
    ]

    result = detect_persistent_water_flow(
        readings,
        {"threshold": 20, "min_consecutive": 6}
    )

    assert len(result) == 1
    assert result[0]["rule"] == "possible_water_leak"


def test_persistent_water_flow_resets_after_normal_reading():
    readings = [
        {"meter_id": 2, "meter_type": "water", "value": 25},
        {"meter_id": 2, "meter_type": "water", "value": 25},
        {"meter_id": 2, "meter_type": "water", "value": 25},
        {"meter_id": 2, "meter_type": "water", "value": 5},
        {"meter_id": 2, "meter_type": "water", "value": 25},
        {"meter_id": 2, "meter_type": "water", "value": 25},
    ]

    result = detect_persistent_water_flow(
        readings,
        {"threshold": 20, "min_consecutive": 4}
    )

    assert result == []


def test_negative_reading_is_rejected():
    readings = [
        {"meter_id": 1, "meter_type": "electricity", "value": -5}
    ]

    with pytest.raises(ValueError):
        detect_threshold_anomalies(
            readings,
            {"electricity": 30}
        )


def test_unknown_meter_type_is_rejected():
    readings = [
        {"meter_id": 1, "meter_type": "gas", "value": 10}
    ]

    with pytest.raises(ValueError):
        detect_threshold_anomalies(readings, {})


def test_combined_anomaly_detection():
    readings = [
        {
            "meter_id": 1,
            "meter_type": "electricity",
            "value": 50,
            "timestamp_utc": "2026-12-02T20:00:00Z"
        }
    ]

    config = {
        "thresholds": {"electricity": 30},
        "zscore": {
            "window": 5,
            "min_periods": 5,
            "threshold": 3
        },
        "night_usage": {
            "start_hour": 0,
            "end_hour": 5,
            "thresholds": {"electricity": 15}
        },
        "water_leak": {
            "threshold": 20,
            "min_consecutive": 6
        },
        "timezone": "Asia/Kolkata"
    }

    result = detect_anomalies(readings, config)

    rules = {item["rule"] for item in result}

    assert "threshold_exceeded" in rules
    assert "night_usage" in rules
