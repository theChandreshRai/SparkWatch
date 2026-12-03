"""Meter assignment must affect resident access, not just the UI label."""

from app.security import create_token
from tests.test_api_core import client, create_meter  # noqa: F401 - reuse isolated database fixture


def test_manager_assigns_meter_and_residents_are_isolated(client):
    meter_id = create_meter(client)
    unit_id = client.get("/api/v1/meters").json()[0]["unit_id"]
    shared_meter = client.post(
        "/api/v1/meters",
        json={"unit_id": unit_id, "meter_type": "water", "label": "Shared water"},
    ).json()["id"]
    building_id = client.get("/api/v1/buildings").json()[0]["id"]

    residents = []
    for name in ("Alice", "Bob"):
        response = client.post(
            "/api/v1/users",
            json={
                "name": name,
                "email": f"{name.lower()}@example.test",
                "password": "safe-password",
                "role": "resident",
                "unit_id": unit_id,
            },
        )
        assert response.status_code == 201
        residents.append(response.json())
    manager = client.post(
        "/api/v1/users",
        json={
            "name": "Manager", "email": "manager@example.test",
            "password": "safe-password", "role": "manager", "building_id": building_id,
        },
    ).json()
    manager_headers = {"Authorization": f"Bearer {create_token(manager['id'])}"}
    alice_headers = {"Authorization": f"Bearer {create_token(residents[0]['id'])}"}
    bob_headers = {"Authorization": f"Bearer {create_token(residents[1]['id'])}"}

    assigned = client.patch(
        f"/api/v1/meters/{meter_id}/assignment",
        json={"user_id": residents[0]["id"]}, headers=manager_headers,
    )
    assert assigned.status_code == 200
    assert assigned.json()["assigned_user_id"] == residents[0]["id"]

    for target_meter, timestamp in (
        (meter_id, "2026-12-02T06:30:00Z"),
        (shared_meter, "2026-12-02T07:30:00Z"),
    ):
        assert client.post(
            "/api/v1/readings",
            json={
                "meter_id": target_meter, "timestamp_utc": timestamp,
                "value": 2, "source": "manual",
            },
        ).status_code == 201

    assert {meter["id"] for meter in client.get("/api/v1/meters", headers=alice_headers).json()} == {meter_id, shared_meter}
    assert {meter["id"] for meter in client.get("/api/v1/meters", headers=bob_headers).json()} == {shared_meter}
    assert {row["meter_id"] for row in client.get("/api/v1/readings", headers=bob_headers).json()} == {shared_meter}
    assert client.get("/api/v1/dashboard/summary", headers=bob_headers).json()["meter_count"] == 1
    assert client.post(
        "/api/v1/readings",
        json={
            "meter_id": meter_id, "timestamp_utc": "2026-12-02T08:30:00Z",
            "value": 2, "source": "manual",
        },
        headers=bob_headers,
    ).status_code == 403
    assert client.patch(
        f"/api/v1/meters/{meter_id}/assignment",
        json={"user_id": residents[1]["id"]}, headers=alice_headers,
    ).status_code == 403

    floor_id = client.get("/api/v1/units").json()[0]["floor_id"]
    other_unit = client.post(
        "/api/v1/units",
        json={"floor_id": floor_id, "name": "Room 102"},
    ).json()["id"]
    other_resident = client.post(
        "/api/v1/users",
        json={
            "name": "Carol", "email": "carol@example.test",
            "password": "safe-password", "role": "resident", "unit_id": other_unit,
        },
    ).json()
    assert client.patch(
        f"/api/v1/meters/{meter_id}/assignment",
        json={"user_id": other_resident["id"]}, headers=manager_headers,
    ).status_code == 422

    other_meter = create_meter(client, "Other Building")
    assert client.patch(
        f"/api/v1/meters/{other_meter}/assignment",
        json={"user_id": residents[0]["id"]}, headers=manager_headers,
    ).status_code == 403
    assert client.patch(
        f"/api/v1/meters/{meter_id}/assignment",
        json={"user_id": 999}, headers=manager_headers,
    ).status_code == 422

    unassigned = client.patch(
        f"/api/v1/meters/{meter_id}/assignment",
        json={"user_id": None}, headers=manager_headers,
    )
    assert unassigned.status_code == 200
    assert unassigned.json()["assigned_user_id"] is None
    assert {meter["id"] for meter in client.get("/api/v1/meters", headers=bob_headers).json()} == {meter_id, shared_meter}
