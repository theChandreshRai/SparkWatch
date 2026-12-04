"""High alert emails are scoped, grouped, and avoid historic imports."""

from datetime import datetime, timedelta, timezone

from app.services import alert_email
from tests.test_api_core import client, create_meter  # noqa: F401 - isolated database fixture


def test_recent_high_alert_rules_share_one_staff_email(client, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "alerts@example.test")
    delivered = []
    monkeypatch.setattr(alert_email, "send_alert_email", lambda recipient, body: delivered.append((recipient, body)))

    meter_id = create_meter(client)
    building_id = client.get("/api/v1/buildings").json()[0]["id"]
    other_building = client.post("/api/v1/buildings", json={"name": "Other"}).json()["id"]
    for name, assigned in (("Local", building_id), ("Other", other_building)):
        response = client.post("/api/v1/users", json={
            "name": name, "email": f"{name.lower()}@example.test",
            "password": "safe-password", "role": "manager", "building_id": assigned,
        })
        assert response.status_code == 201

    start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) - timedelta(hours=12)
    for index in range(12):
        response = client.post("/api/v1/readings", json={
            "meter_id": meter_id, "timestamp_utc": (start + timedelta(hours=index)).isoformat(),
            "value": 5 + index % 3, "source": "manual",
        })
        assert response.status_code == 201
    response = client.post("/api/v1/readings", json={
        "meter_id": meter_id, "timestamp_utc": (start + timedelta(hours=12)).isoformat(),
        "value": 15, "source": "manual",
    })
    assert response.status_code == 201
    assert {address for address, _ in delivered} == {"admin@example.test", "local@example.test"}
    assert len(delivered) == 2
    for _, body in delivered:
        assert "threshold exceeded" in body
        assert "rolling zscore" in body
        assert body.count("Rules:") == 1


def test_old_high_reading_does_not_send_email(client, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "alerts@example.test")
    delivered = []
    monkeypatch.setattr(alert_email, "send_alert_email", lambda *args: delivered.append(args))
    meter_id = create_meter(client)
    old = datetime.now(timezone.utc) - timedelta(days=2)
    response = client.post("/api/v1/readings", json={
        "meter_id": meter_id, "timestamp_utc": old.isoformat(),
        "value": 15, "source": "manual",
    })
    assert response.status_code == 201
    assert delivered == []


def test_csv_batch_groups_multiple_high_readings_in_one_email(client, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "alerts@example.test")
    delivered = []
    monkeypatch.setattr(alert_email, "send_alert_email", lambda recipient, body: delivered.append((recipient, body)))
    first_meter = create_meter(client)
    unit_id = client.get("/api/v1/meters").json()[0]["unit_id"]
    second_meter = client.post("/api/v1/meters", json={
        "unit_id": unit_id, "meter_type": "electricity", "label": "Second meter"
    }).json()["id"]
    timestamp = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    csv_text = (
        "meter_id,timestamp_utc,value,source\n"
        f"{first_meter},{timestamp},15,csv\n"
        f"{second_meter},{timestamp},16,csv\n"
    )
    response = client.post("/api/v1/readings/upload", files={
        "file": ("readings.csv", csv_text, "text/csv")
    })
    assert response.status_code == 200
    assert response.json()["accepted"] == 2
    assert len(delivered) == 1
    assert delivered[0][0] == "admin@example.test"
    assert delivered[0][1].count("Rules:") == 2
