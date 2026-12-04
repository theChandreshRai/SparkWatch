"""The dashboard average uses complete IST days and each user's meter scope."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from app.security import create_token
from tests.test_api_core import client, create_meter  # noqa: F401 - isolated database fixture


def add_reading(client, meter_id, timestamp, value):
    response = client.post("/api/v1/readings", json={
        "meter_id": meter_id,
        "timestamp_utc": timestamp.astimezone(timezone.utc).isoformat(),
        "value": value,
        "source": "manual",
    })
    assert response.status_code == 201


def test_daily_average_uses_previous_14_days_and_role_scope(client):
    first_electricity = create_meter(client, "First Building")
    first_building = client.get("/api/v1/buildings").json()[0]["id"]
    first_unit = client.get("/api/v1/meters").json()[0]["unit_id"]
    first_water = client.post("/api/v1/meters", json={
        "unit_id": first_unit, "meter_type": "water", "label": "First water"
    }).json()["id"]
    second_electricity = create_meter(client, "Second Building")
    second_unit = next(m["unit_id"] for m in client.get("/api/v1/meters").json()
                       if m["id"] == second_electricity)
    second_water = client.post("/api/v1/meters", json={
        "unit_id": second_unit, "meter_type": "water", "label": "Second water"
    }).json()["id"]

    today_start = datetime.now(ZoneInfo("Asia/Kolkata")).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    add_reading(client, first_electricity, today_start - timedelta(days=14), 28)
    add_reading(client, first_electricity, today_start - timedelta(days=1), 14)
    add_reading(client, first_water, today_start - timedelta(days=1), 140)
    add_reading(client, second_electricity, today_start - timedelta(days=1), 28)
    add_reading(client, second_water, today_start - timedelta(days=1), 280)
    add_reading(client, first_electricity, today_start - timedelta(days=15), 100)
    add_reading(client, first_electricity, today_start, 100)

    admin_average = client.get("/api/v1/dashboard/daily-average").json()
    assert admin_average["days"] == 14
    assert admin_average["electricity_kwh_per_day"] == pytest.approx(5)
    assert admin_average["water_litres_per_day"] == pytest.approx(30)
    assert admin_average["electricity_readings"] == 3
    assert admin_average["water_readings"] == 2
    assert datetime.fromisoformat(admin_average["period_start"]).astimezone(
        ZoneInfo("Asia/Kolkata")
    ) == today_start - timedelta(days=14)

    manager = client.post("/api/v1/users", json={
        "name": "Manager", "email": "average-manager@example.test", "password": "safe-password",
        "role": "manager", "building_id": first_building,
    }).json()
    resident = client.post("/api/v1/users", json={
        "name": "Resident", "email": "average-resident@example.test", "password": "safe-password",
        "role": "resident", "unit_id": first_unit,
    }).json()
    for account in (manager, resident):
        scoped = client.get("/api/v1/dashboard/daily-average", headers={
            "Authorization": f"Bearer {create_token(account['id'])}"
        }).json()
        assert scoped["electricity_kwh_per_day"] == pytest.approx(3)
        assert scoped["water_litres_per_day"] == pytest.approx(10)


def test_daily_average_reports_no_readings(client):
    create_meter(client)
    result = client.get("/api/v1/dashboard/daily-average").json()
    assert result["electricity_readings"] == 0
    assert result["water_readings"] == 0
    assert result["electricity_kwh_per_day"] == 0
    assert result["water_litres_per_day"] == 0
