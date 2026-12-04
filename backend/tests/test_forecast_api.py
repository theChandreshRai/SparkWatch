"""Forecast API must aggregate real usage and respect meter permissions."""

from app.security import create_token
from tests.test_api_core import client, create_meter  # noqa: F401 - isolated database fixture


def test_forecast_uses_ist_daily_totals(client):
    meter_id = create_meter(client)
    for timestamp, value in (
        ("2026-12-02T18:00:00Z", 2),  # 23:30 IST on December 2
        ("2026-12-02T18:15:00Z", 3),  # 23:45 IST on December 2
        ("2026-12-02T19:00:00Z", 7),  # 00:30 IST on December 3
    ):
        response = client.post(
            "/api/v1/readings",
            json={
                "meter_id": meter_id,
                "timestamp_utc": timestamp,
                "value": value,
                "source": "manual",
            },
        )
        assert response.status_code == 201

    response = client.get(
        "/api/v1/insights/forecast",
        params={"meter_id": meter_id, "horizon_days": 2},
    )
    assert response.status_code == 200
    forecast = response.json()
    assert forecast["meter_id"] == meter_id
    assert forecast["unit"] == "kWh"
    assert forecast["history_days"] == 2
    assert forecast["history_start"] == "2026-12-02"
    assert forecast["history_end"] == "2026-12-03"
    assert [point["date"] for point in forecast["forecasts"]] == [
        "2026-12-04", "2026-12-05"
    ]
    assert [point["usage"] for point in forecast["forecasts"]] == [6.0, 6.0]
    assert forecast["method"] == "overall_average_fallback"


def test_forecast_requires_history_and_valid_horizon(client):
    meter_id = create_meter(client)
    url = "/api/v1/insights/forecast"
    assert client.get(url, params={"meter_id": meter_id}).status_code == 422
    assert client.get(url, params={"meter_id": meter_id, "horizon_days": 0}).status_code == 422
    assert client.get(url, params={"meter_id": 999}).status_code == 404


def test_forecast_cannot_read_another_building(client):
    first_meter = create_meter(client)
    other_meter = create_meter(client, "Other Building")
    building_id = client.get("/api/v1/buildings").json()[0]["id"]
    manager = client.post(
        "/api/v1/users",
        json={
            "name": "Manager",
            "email": "manager@example.test",
            "password": "safe-password",
            "role": "manager",
            "building_id": building_id,
        },
    ).json()
    headers = {"Authorization": f"Bearer {create_token(manager['id'])}"}
    for meter_id in (first_meter, other_meter):
        assert client.post(
            "/api/v1/readings",
            json={
                "meter_id": meter_id,
                "timestamp_utc": "2026-12-02T06:30:00Z",
                "value": 5,
                "source": "manual",
            },
        ).status_code == 201

    assert client.get(
        "/api/v1/insights/forecast", params={"meter_id": first_meter}, headers=headers
    ).status_code == 200
    assert client.get(
        "/api/v1/insights/forecast", params={"meter_id": other_meter}, headers=headers
    ).status_code == 403
