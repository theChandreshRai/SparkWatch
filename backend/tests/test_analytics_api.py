"""Analytics routes use validated assumptions and the caller's database scope."""

from datetime import datetime, timedelta, timezone

from app.security import create_token
from tests.test_api_core import client, create_meter  # noqa: F401 - isolated database fixture


def reading(client, meter_id, value, timestamp="2026-12-02T06:30:00Z"):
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


def test_bill_estimate_uses_supplied_slabs(client):
    payload = {
        "meter_type": "electricity",
        "usage": 120,
        "slabs": [{"up_to": 100, "rate": 5}, {"up_to": None, "rate": 7}],
        "fixed_charge": 10,
    }
    response = client.post("/api/v1/insights/bill-estimate", json=payload)
    assert response.status_code == 200
    bill = response.json()
    assert bill["unit"] == "kWh"
    assert bill["currency"] == "INR"
    assert bill["energy_charge"] == 640
    assert bill["total_bill"] == 650
    assert [row["charge"] for row in bill["breakdown"]] == [500, 140]
    assert client.post(
        "/api/v1/insights/bill-estimate",
        json={**payload, "slabs": [{"up_to": 100, "rate": 5}]},
    ).status_code == 422
    assert client.post(
        "/api/v1/insights/bill-estimate", json=payload,
        headers={"Authorization": "Bearer invalid"},
    ).status_code == 401


def test_carbon_uses_stored_readings_and_resident_scope(client):
    electricity = create_meter(client)
    unit_id = client.get("/api/v1/meters").json()[0]["unit_id"]
    water = client.post(
        "/api/v1/meters",
        json={"unit_id": unit_id, "meter_type": "water", "label": "Water"},
    ).json()["id"]
    reading(client, electricity, 10)
    reading(client, water, 100)
    admin_result = client.get("/api/v1/sustainability/carbon").json()
    assert admin_result["reading_count"] == 2
    assert admin_result["total_emissions_kg"] == 7.1
    assert admin_result["illustrative_only"] is True

    resident = client.post(
        "/api/v1/users",
        json={
            "name": "Alice", "email": "alice@example.test", "password": "safe-password",
            "role": "resident", "unit_id": unit_id,
        },
    ).json()
    assert client.patch(
        f"/api/v1/meters/{electricity}/assignment", json={"user_id": resident["id"]}
    ).status_code == 200
    other_resident = client.post(
        "/api/v1/users",
        json={
            "name": "Bob", "email": "bob@example.test", "password": "safe-password",
            "role": "resident", "unit_id": unit_id,
        },
    ).json()
    headers = {"Authorization": f"Bearer {create_token(other_resident['id'])}"}
    result = client.get("/api/v1/sustainability/carbon", headers=headers).json()
    assert result["reading_count"] == 1
    assert result["electricity_kwh"] == 0
    assert result["water_litres"] == 100


def test_wing_leaderboard_ranks_complete_wings_and_restricts_roles(client):
    a_electricity = create_meter(client)
    building_id = client.get("/api/v1/buildings").json()[0]["id"]
    first_unit = client.get("/api/v1/meters").json()[0]["unit_id"]
    floor_id = client.get("/api/v1/units").json()[0]["floor_id"]
    second_unit = client.post(
        "/api/v1/units",
        json={"floor_id": floor_id, "name": "Room 102", "wing": "B"},
    ).json()["id"]
    a_water = client.post(
        "/api/v1/meters",
        json={"unit_id": first_unit, "meter_type": "water", "label": "A water"},
    ).json()["id"]
    b_electricity = client.post(
        "/api/v1/meters",
        json={"unit_id": second_unit, "meter_type": "electricity", "label": "B electric"},
    ).json()["id"]
    b_water = client.post(
        "/api/v1/meters",
        json={"unit_id": second_unit, "meter_type": "water", "label": "B water"},
    ).json()["id"]
    for name, unit_id in (("Alice", first_unit), ("Bob", second_unit)):
        assert client.post(
            "/api/v1/users",
            json={
                "name": name, "email": f"{name.lower()}@example.test",
                "password": "safe-password", "role": "resident", "unit_id": unit_id,
            },
        ).status_code == 201
    for meter_id, value in (
        (a_electricity, 10), (a_water, 100), (b_electricity, 20), (b_water, 200)
    ):
        reading(client, meter_id, value)
    response = client.get(
        "/api/v1/sustainability/leaderboard", params={"building_id": building_id}
    )
    assert response.status_code == 200
    assert [row["name"] for row in response.json()["rankings"]] == ["A", "B"]
    assert [row["rank"] for row in response.json()["rankings"]] == [1, 2]

    resident = client.get("/api/v1/users").json()[1]
    headers = {"Authorization": f"Bearer {create_token(resident['id'])}"}
    assert client.get(
        "/api/v1/sustainability/leaderboard",
        params={"building_id": building_id}, headers=headers,
    ).status_code == 403

    other_building = client.post(
        "/api/v1/buildings", json={"name": "Other Building"}
    ).json()["id"]
    manager = client.post(
        "/api/v1/users",
        json={
            "name": "Other Manager", "email": "other-manager@example.test",
            "password": "safe-password", "role": "manager",
            "building_id": other_building,
        },
    ).json()
    manager_headers = {"Authorization": f"Bearer {create_token(manager['id'])}"}
    assert client.get(
        "/api/v1/sustainability/leaderboard",
        params={"building_id": building_id}, headers=manager_headers,
    ).status_code == 403


def test_rule_insights_compare_recent_periods_and_alerts(client):
    meter_id = create_meter(client)
    now = datetime.now(timezone.utc)
    reading(client, meter_id, 5, (now - timedelta(days=8)).isoformat())
    reading(client, meter_id, 15, (now - timedelta(days=1)).isoformat())
    response = client.get("/api/v1/insights/rules", params={"period_days": 7})
    assert response.status_code == 200
    result = response.json()
    assert result["summary"]["electricity_kwh"] == 15
    assert result["summary"]["previous_electricity_kwh"] == 5
    assert result["summary"]["active_alerts"] >= 1
    titles = {item["title"] for item in result["insights"]}
    assert "Electricity usage increased" in titles
    assert "Active alerts need attention" in titles
