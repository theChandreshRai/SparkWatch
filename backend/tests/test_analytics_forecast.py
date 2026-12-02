
from datetime import date, timedelta

import pytest

from backend.analytics.forecast import forecast_usage


def make_history(start_date, values):
    return [
        {
            "date": (start_date + timedelta(days=i)).isoformat(),
            "usage": value,
        }
        for i, value in enumerate(values)
    ]


def test_forecast_uses_same_weekday_average():
    # Two weeks of data: each weekday has two observations.
    start = date(2026, 11, 2)  # Monday

    history = make_history(
        start,
        [10, 20, 30, 40, 50, 60, 70,
         12, 22, 32, 42, 52, 62, 72],
    )

    result = forecast_usage(history, days=7)

    assert result["history_days"] == 14
    assert result["forecast_days"] == 7
    assert result["method"] == "same_weekday_average"

    # Next Monday: average of 10 and 12.
    assert result["forecasts"][0]["usage"] == 11.0


def test_forecast_uses_fallback_with_insufficient_weekday_history():
    history = [
        {"date": "2026-11-01", "usage": 10},
        {"date": "2026-11-02", "usage": 20},
        {"date": "2026-11-03", "usage": 30},
    ]

    result = forecast_usage(history, days=2)

    assert result["method"] == "overall_average_fallback"
    assert result["forecasts"][0]["usage"] == 20.0
    assert result["forecasts"][1]["usage"] == 20.0


def test_forecast_sorts_unsorted_input():
    history = [
        {"date": "2026-11-03", "usage": 30},
        {"date": "2026-11-01", "usage": 10},
        {"date": "2026-11-02", "usage": 20},
    ]

    result = forecast_usage(history, days=1)

    assert result["forecasts"][0]["date"] == "2026-11-04"


def test_forecast_rejects_negative_usage():
    history = [{"date": "2026-11-01", "usage": -5}]

    with pytest.raises(ValueError):
        forecast_usage(history)


def test_forecast_rejects_duplicate_dates():
    history = [
        {"date": "2026-11-01", "usage": 10},
        {"date": "2026-11-01", "usage": 20},
    ]

    with pytest.raises(ValueError):
        forecast_usage(history)


def test_forecast_rejects_invalid_usage():
    history = [{"date": "2026-11-01", "usage": float("nan")}]

    with pytest.raises(ValueError):
        forecast_usage(history)


def test_forecast_rejects_invalid_days():
    history = [{"date": "2026-11-01", "usage": 10}]

    with pytest.raises(ValueError):
        forecast_usage(history, days=0)
