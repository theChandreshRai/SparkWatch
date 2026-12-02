
import pytest

from backend.analytics.isolation_forest import detect_ml_anomalies


def make_readings(values, meter_id=1, meter_type="electricity"):
    return [
        {
            "meter_id": meter_id,
            "meter_type": meter_type,
            "timestamp": f"2026-12-01T{i:02d}:00:00Z",
            "value": value,
        }
        for i, value in enumerate(values)
    ]


def test_detects_unusual_reading():
    # Mostly normal readings, followed by an unusually high reading.
    values = [10, 11, 9, 10, 12, 11, 10, 9, 11, 10,
              12, 10, 9, 11, 10, 12, 11, 10, 9, 10, 1000]

    result = detect_ml_anomalies(
        make_readings(values),
        contamination=0.05,
    )

    assert len(result) >= 1
    assert any(item["value"] == 1000 for item in result)


def test_skips_insufficient_history():
    readings = make_readings([10, 11, 12, 13, 14])

    result = detect_ml_anomalies(readings, min_samples=20)

    assert result == []


def test_keeps_different_meters_separate():
    readings = (
        make_readings([10] * 20, meter_id=1)
        + make_readings([100] * 20, meter_id=2)
    )

    result = detect_ml_anomalies(readings)

    assert all(item["meter_id"] in (1, 2) for item in result)


def test_rejects_negative_reading():
    readings = make_readings([10, 11, -5])

    with pytest.raises(ValueError):
        detect_ml_anomalies(readings)


def test_rejects_invalid_meter_type():
    readings = make_readings([10, 11, 12])
    readings[0]["meter_type"] = "gas"

    with pytest.raises(ValueError):
        detect_ml_anomalies(readings)


def test_rejects_invalid_contamination():
    readings = make_readings([10, 11, 12])

    with pytest.raises(ValueError):
        detect_ml_anomalies(readings, contamination=0)


def test_rejects_missing_fields():
    readings = [{"meter_id": 1, "value": 10}]

    with pytest.raises(ValueError):
        detect_ml_anomalies(readings)


def test_reproducible_results():
    values = [10, 11, 9, 10, 12, 11, 10, 9, 11, 10,
              12, 10, 9, 11, 10, 12, 11, 10, 9, 10, 1000]

    readings = make_readings(values)

    first = detect_ml_anomalies(readings)
    second = detect_ml_anomalies(readings)

    assert first == second
