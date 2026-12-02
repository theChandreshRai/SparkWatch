
import pytest

from backend.analytics.ai_insights import generate_insights


def test_detects_electricity_increase():
    result = generate_insights({
        "electricity_kwh": 120,
        "previous_electricity_kwh": 100,
    })

    assert result[0]["title"] == "Electricity usage increased"
    assert "20.0%" in result[0]["message"]


def test_detects_water_decrease():
    result = generate_insights({
        "water_litres": 80,
        "previous_water_litres": 100,
    })

    assert result[0]["title"] == "Water usage decreased"


def test_reports_active_alerts():
    result = generate_insights({"active_alerts": 3})

    assert result[0]["title"] == "Active alerts need attention"
    assert "3 active alerts" in result[0]["message"]


def test_reports_possible_water_leak():
    result = generate_insights(
        {},
        anomalies=[
            {
                "meter_type": "water",
                "rule": "persistent_water_flow",
                "severity": "warning",
            }
        ],
    )

    assert result[0]["title"] == "Possible water leak detected"
    assert "may indicate a leak" in result[0]["message"]


def test_reports_nighttime_usage():
    result = generate_insights(
        {},
        anomalies=[
            {
                "meter_type": "electricity",
                "rule": "night_usage",
                "severity": "warning",
            }
        ],
    )

    assert result[0]["title"] == "Unusual nighttime usage"


def test_summarizes_forecast():
    result = generate_insights(
        {},
        forecast={
            "forecasts": [
                {"date": "2026-12-03", "usage": 10},
                {"date": "2026-12-04", "usage": 20},
            ]
        },
    )

    assert result[0]["title"] == "Usage forecast available"
    assert "15.00 units" in result[0]["message"]


def test_returns_fallback_when_no_data():
    result = generate_insights({})

    assert len(result) == 1
    assert result[0]["source"] == "fallback"


def test_rejects_negative_usage():
    with pytest.raises(ValueError):
        generate_insights({"electricity_kwh": -10})


def test_rejects_invalid_summary():
    with pytest.raises(ValueError):
        generate_insights([])


def test_rejects_invalid_forecast():
    with pytest.raises(ValueError):
        generate_insights(
            {},
            forecast={"forecasts": [{"usage": -5}]},
        )
