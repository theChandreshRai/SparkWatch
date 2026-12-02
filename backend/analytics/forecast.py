
"""Simple, deterministic daily usage forecasting."""

from datetime import date, timedelta
from math import isfinite
from statistics import mean
from collections import defaultdict


def forecast_usage(daily_usage: list[dict], days: int = 30) -> dict:
    """
    Forecast future daily usage using historical weekday averages.

    Input format:
        [
            {"date": "2026-11-01", "usage": 24.5},
            {"date": "2026-11-02", "usage": 26.0},
        ]

    A weekday average is used when at least two historical observations
    exist for that weekday. Otherwise, the overall historical average
    is used as a fallback.

    Returns a dictionary containing forecast dates, usage estimates,
    the method used, and the history length.
    """
    if not isinstance(days, int) or isinstance(days, bool) or days < 1:
        raise ValueError("days must be a positive integer")

    if not isinstance(daily_usage, list) or not daily_usage:
        raise ValueError("daily_usage must be a non-empty list")

    cleaned = []
    seen_dates = set()

    for item in daily_usage:
        if not isinstance(item, dict):
            raise ValueError("Each reading must be a dictionary")

        if "date" not in item or "usage" not in item:
            raise ValueError("Each reading must contain date and usage")

        try:
            reading_date = date.fromisoformat(str(item["date"]))
        except (TypeError, ValueError):
            raise ValueError(f"Invalid date: {item['date']}")

        if reading_date in seen_dates:
            raise ValueError(f"Duplicate date: {reading_date}")

        value = item["usage"]

        if isinstance(value, bool):
            raise ValueError("Usage must be a finite non-negative number")

        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Usage must be a finite non-negative number")

        if not isfinite(value) or value < 0:
            raise ValueError("Usage must be a finite non-negative number")

        seen_dates.add(reading_date)
        cleaned.append({"date": reading_date, "usage": value})

    cleaned.sort(key=lambda row: row["date"])

    weekday_values = defaultdict(list)

    for row in cleaned:
        weekday_values[row["date"].weekday()].append(row["usage"])

    overall_average = mean(row["usage"] for row in cleaned)
    last_date = cleaned[-1]["date"]

    forecasts = []
    methods_used = set()

    for offset in range(1, days + 1):
        forecast_date = last_date + timedelta(days=offset)
        weekday_history = weekday_values[forecast_date.weekday()]

        if len(weekday_history) >= 2:
            predicted_usage = mean(weekday_history)
            method = "same_weekday_average"
        else:
            predicted_usage = overall_average
            method = "overall_average_fallback"

        forecasts.append({
            "date": forecast_date.isoformat(),
            "usage": round(predicted_usage, 4),
            "method": method,
        })

        methods_used.add(method)

    overall_method = (
        next(iter(methods_used))
        if len(methods_used) == 1
        else "same_weekday_average_with_fallback"
    )

    return {
        "method": overall_method,
        "history_days": len(cleaned),
        "forecast_days": days,
        "forecasts": forecasts,
    }
