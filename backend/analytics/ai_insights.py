
"""Deterministic insights from aggregated SparkWatch analytics."""


def generate_insights(
    summary: dict,
    anomalies: list[dict] | None = None,
    forecast: dict | None = None,
) -> list[dict]:
    """
    Generate readable insights from aggregate usage statistics.

    Expected summary fields (all optional):
        electricity_kwh
        previous_electricity_kwh
        water_litres
        previous_water_litres
        active_alerts

    Anomalies may contain:
        meter_type, rule, severity, message

    Forecast may contain:
        forecasts: [{"date": "...", "usage": 12.5, ...}]

    Returns a list of dictionaries with title, message, severity and source.
    """

    if not isinstance(summary, dict):
        raise ValueError("summary must be a dictionary")

    if anomalies is None:
        anomalies = []

    if not isinstance(anomalies, list):
        raise ValueError("anomalies must be a list")

    if forecast is not None and not isinstance(forecast, dict):
        raise ValueError("forecast must be a dictionary")

    def read_number(data, key):
        if key not in data or data[key] is None:
            return None

        value = data[key]

        if isinstance(value, bool):
            raise ValueError(f"{key} must be a finite non-negative number")

        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{key} must be a finite non-negative number")

        from math import isfinite

        if not isfinite(value) or value < 0:
            raise ValueError(f"{key} must be a finite non-negative number")

        return value

    insights = []

    # Compare current and previous electricity usage.
    current_electricity = read_number(summary, "electricity_kwh")
    previous_electricity = read_number(summary, "previous_electricity_kwh")

    if current_electricity is not None and previous_electricity is not None:
        if previous_electricity > 0:
            change = (
                (current_electricity - previous_electricity)
                / previous_electricity
            ) * 100

            if change >= 10:
                insights.append({
                    "title": "Electricity usage increased",
                    "message": (
                        f"Electricity consumption increased by "
                        f"{change:.1f}% compared with the previous period. "
                        "Review usage patterns to identify possible causes."
                    ),
                    "severity": "warning",
                    "source": "usage_comparison",
                })

            elif change <= -10:
                insights.append({
                    "title": "Electricity usage decreased",
                    "message": (
                        f"Electricity consumption decreased by "
                        f"{abs(change):.1f}% compared with the previous period."
                    ),
                    "severity": "success",
                    "source": "usage_comparison",
                })

        elif current_electricity > 0:
            insights.append({
                "title": "Electricity usage started",
                "message": (
                    "Current electricity usage is above zero, while the "
                    "previous period recorded zero usage."
                ),
                "severity": "info",
                "source": "usage_comparison",
            })

    # Compare current and previous water usage.
    current_water = read_number(summary, "water_litres")
    previous_water = read_number(summary, "previous_water_litres")

    if current_water is not None and previous_water is not None:
        if previous_water > 0:
            change = (
                (current_water - previous_water) / previous_water
            ) * 100

            if change >= 10:
                insights.append({
                    "title": "Water usage increased",
                    "message": (
                        f"Water consumption increased by {change:.1f}% "
                        "compared with the previous period. "
                        "Review consumption and check for possible wastage."
                    ),
                    "severity": "warning",
                    "source": "usage_comparison",
                })

            elif change <= -10:
                insights.append({
                    "title": "Water usage decreased",
                    "message": (
                        f"Water consumption decreased by {abs(change):.1f}% "
                        "compared with the previous period."
                    ),
                    "severity": "success",
                    "source": "usage_comparison",
                })

        elif current_water > 0:
            insights.append({
                "title": "Water usage started",
                "message": (
                    "Current water usage is above zero, while the "
                    "previous period recorded zero usage."
                ),
                "severity": "info",
                "source": "usage_comparison",
            })

    # Summarize active alerts.
    active_alerts = read_number(summary, "active_alerts")

    if active_alerts is not None and active_alerts > 0:
        insights.append({
            "title": "Active alerts need attention",
            "message": (
                f"There are {int(active_alerts)} active alerts. "
                "Review them to identify unusual consumption."
            ),
            "severity": "warning",
            "source": "alert_summary",
        })

    # Convert anomaly metadata into readable insights.
    for anomaly in anomalies:
        if not isinstance(anomaly, dict):
            raise ValueError("Each anomaly must be a dictionary")

        meter_type = anomaly.get("meter_type", "resource")
        rule = anomaly.get("rule", "unusual_usage")
        severity = anomaly.get("severity", "warning")

        if meter_type not in ("electricity", "water"):
            meter_type = "resource"

        if severity not in ("info", "warning", "critical"):
            severity = "warning"

        if rule in ("persistent_water_flow", "possible_leak"):
            title = "Possible water leak detected"
            message = (
                "Persistent water flow was detected. This may indicate "
                "a leak; inspect the meter or plumbing to confirm."
            )
        elif rule == "night_usage":
            title = "Unusual nighttime usage"
            message = (
                f"Unusual nighttime {meter_type} consumption was detected. "
                "Review equipment and usage schedules."
            )
        else:
            title = f"Unusual {meter_type} consumption"
            message = (
                f"An anomaly detection rule identified unusual "
                f"{meter_type} consumption. Review the affected meter."
            )

        insights.append({
            "title": title,
            "message": message,
            "severity": severity,
            "source": "anomaly_detection",
        })

    # Summarize the supplied forecast without inventing predictions.
    if forecast is not None:
        forecasts = forecast.get("forecasts", [])

        if not isinstance(forecasts, list):
            raise ValueError("forecast.forecasts must be a list")

        valid_forecasts = []

        for item in forecasts:
            if not isinstance(item, dict) or "usage" not in item:
                raise ValueError("Each forecast must contain usage")

            value = read_number(item, "usage")

            if value is not None:
                valid_forecasts.append(value)

        if valid_forecasts:
            average = sum(valid_forecasts) / len(valid_forecasts)

            insights.append({
                "title": "Usage forecast available",
                "message": (
                    f"The forecast estimates average daily usage of "
                    f"{average:.2f} units over the next "
                    f"{len(valid_forecasts)} days. "
                    "Use this estimate for resource planning."
                ),
                "severity": "info",
                "source": "forecast",
            })

    if not insights:
        insights.append({
            "title": "No significant insights",
            "message": (
                "There is not enough information to identify a significant "
                "usage change or active issue."
            ),
            "severity": "info",
            "source": "fallback",
        })

    return insights
