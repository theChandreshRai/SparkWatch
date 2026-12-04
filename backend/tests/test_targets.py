"""Savings targets use IST dates and obey building permissions."""

from app.security import create_token
from tests.test_api_core import client, create_meter  # noqa: F401 - isolated database fixture


def test_target_progress_uses_ist_day_boundaries(client):
    meter_id = create_meter(client)
    building_id = client.get("/api/v1/buildings").json()[0]["id"]
    for timestamp, value in (
        ("2026-12-02T18:00:00Z", 2),  # 23:30 IST on December 2
        ("2026-12-02T19:00:00Z", 7),  # 00:30 IST on December 3
    ):
        assert client.post(
            "/api/v1/readings",
            json={"meter_id": meter_id, "timestamp_utc": timestamp,
                  "value": value, "source": "manual"},
        ).status_code == 201
    payload = {
        "building_id": building_id, "meter_type": "electricity",
        "period_start": "2026-12-03", "period_end": "2026-12-03", "target_usage": 10,
    }
    response = client.post("/api/v1/targets", json=payload)
    assert response.status_code == 201
    target = response.json()
    assert target["actual_usage"] == 7
    assert target["reading_count"] == 1
    assert target["progress_percent"] == 70
    assert target["status"] == "met"
    assert client.get("/api/v1/targets").json()[0]["id"] == target["id"]
    assert client.post("/api/v1/targets", json=payload).status_code == 409
    assert client.post(
        "/api/v1/targets", json={**payload, "period_end": "2026-12-02"}
    ).status_code == 422


def test_manager_targets_stay_in_own_building(client):
    create_meter(client)
    create_meter(client, "Other Building")
    buildings = client.get("/api/v1/buildings").json()
    manager = client.post(
        "/api/v1/users",
        json={"name": "Manager", "email": "manager@example.test",
              "password": "safe-password", "role": "manager",
              "building_id": buildings[0]["id"]},
    ).json()
    headers = {"Authorization": f"Bearer {create_token(manager['id'])}"}
    payload = {
        "building_id": buildings[0]["id"], "meter_type": "water",
        "period_start": "2026-12-01", "period_end": "2026-12-31", "target_usage": 100,
    }
    assert client.post("/api/v1/targets", json=payload, headers=headers).status_code == 201
    assert client.post(
        "/api/v1/targets", json={**payload, "building_id": buildings[1]["id"]},
        headers=headers,
    ).status_code == 403
    assert client.get(
        "/api/v1/targets", params={"building_id": buildings[1]["id"]}, headers=headers
    ).status_code == 403
    assert len(client.get("/api/v1/targets", headers=headers).json()) == 1

    unit_id = client.get("/api/v1/meters").json()[0]["unit_id"]
    resident = client.post(
        "/api/v1/users",
        json={"name": "Resident", "email": "resident@example.test",
              "password": "safe-password", "role": "resident", "unit_id": unit_id},
    ).json()
    resident_headers = {"Authorization": f"Bearer {create_token(resident['id'])}"}
    assert client.get("/api/v1/targets", headers=resident_headers).status_code == 403
