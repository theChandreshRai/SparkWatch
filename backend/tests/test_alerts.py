"""Readings produce stored alerts, including through CSV, with role scoped access."""

from app.security import create_token
from tests.test_api_core import client, create_meter  # noqa: F401 - isolated database fixture


def post_reading(client, meter_id, hour, value):
    return client.post(
        "/api/v1/readings",
        json={
            "meter_id": meter_id,
            "timestamp_utc": f"2026-12-02T{hour:02d}:30:00Z",
            "value": value,
            "source": "manual",
        },
    )


def test_new_reading_creates_alert_and_summary_count(client):
    meter_id = create_meter(client)
    assert post_reading(client, meter_id, 6, 3.0).status_code == 201
    assert client.get("/api/v1/alerts").json() == []

    spike = post_reading(client, meter_id, 7, 15.0)
    assert spike.status_code == 201
    alerts = client.get("/api/v1/alerts", params={"status": "new"}).json()
    assert len(alerts) == 1
    assert alerts[0]["reading_id"] == spike.json()["id"]
    assert alerts[0]["meter_id"] == meter_id
    assert alerts[0]["rule"] == "threshold_exceeded"
    assert alerts[0]["status"] == "new"
    assert client.get("/api/v1/dashboard/summary").json()["active_alerts"] == 1

    assert post_reading(client, meter_id, 7, 15.0).status_code == 409
    assert len(client.get("/api/v1/alerts").json()) == 1


def test_csv_import_runs_same_detection(client):
    meter_id = create_meter(client)
    csv_text = (
        "meter_id,timestamp_utc,value,source\n"
        f"{meter_id},2026-12-02T06:30:00Z,2,csv\n"
        f"{meter_id},2026-12-02T07:30:00Z,15,csv\n"
    )
    response = client.post(
        "/api/v1/readings/upload",
        files={"file": ("readings.csv", csv_text, "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["accepted"] == 2
    assert [alert["rule"] for alert in client.get("/api/v1/alerts").json()] == [
        "threshold_exceeded"
    ]


def test_resident_only_sees_alerts_for_assigned_meter(client):
    first_meter = create_meter(client)
    unit_id = client.get("/api/v1/meters").json()[0]["unit_id"]
    second_meter = client.post(
        "/api/v1/meters",
        json={"unit_id": unit_id, "meter_type": "electricity", "label": "Other"},
    ).json()["id"]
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
    for meter_id, resident in zip((first_meter, second_meter), residents):
        assert client.patch(
            f"/api/v1/meters/{meter_id}/assignment", json={"user_id": resident["id"]}
        ).status_code == 200
        assert post_reading(client, meter_id, 7, 15).status_code == 201

    for meter_id, resident in zip((first_meter, second_meter), residents):
        headers = {"Authorization": f"Bearer {create_token(resident['id'])}"}
        alerts = client.get("/api/v1/alerts", headers=headers).json()
        assert [alert["meter_id"] for alert in alerts] == [meter_id]
        assert client.get("/api/v1/dashboard/summary", headers=headers).json()[
            "active_alerts"
        ] == 1
