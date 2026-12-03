"""Exercise the first stored reading flow without touching a local PostgreSQL database."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import get_session
from app.main import app
from app.models import Base, User
from app.security import create_token, hash_password


@pytest.fixture
def client(monkeypatch):
    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)
    monkeypatch.setenv("JWT_SECRET", "test-secret-for-sparkwatch-that-is-long-enough")
    with Session(test_engine) as session:
        admin = User(
            name="Test Admin",
            email="admin@example.test",
            password_hash=hash_password("test-password"),
            role="admin",
        )
        session.add(admin)
        session.commit()
        admin_id = admin.id

    def test_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = test_session
    try:
        with TestClient(app) as test_client:
            test_client.headers.update({"Authorization": f"Bearer {create_token(admin_id)}"})
            yield test_client
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def create_meter(client: TestClient, building_name: str = "Demo Hostel") -> int:
    building = client.post("/api/v1/buildings", json={"name": building_name})
    assert building.status_code == 201
    floor = client.post(
        "/api/v1/floors", json={"building_id": building.json()["id"], "label": "Ground"}
    )
    assert floor.status_code == 201
    unit = client.post(
        "/api/v1/units", json={"floor_id": floor.json()["id"], "name": "Room 101", "wing": "A"}
    )
    assert unit.status_code == 201
    meter = client.post(
        "/api/v1/meters",
        json={"unit_id": unit.json()["id"], "meter_type": "electricity", "label": "Main"},
    )
    assert meter.status_code == 201
    return meter.json()["id"]


def test_health_and_inventory(client: TestClient):
    assert client.get("/health").json() == {"status": "ok"}
    meter_id = create_meter(client)
    assert client.get("/api/v1/buildings").json()[0]["name"] == "Demo Hostel"
    assert client.get("/api/v1/meters").json()[0]["id"] == meter_id
    assert client.post("/api/v1/buildings", json={"name": " Demo Hostel "}).status_code == 409
    assert client.post("/api/v1/buildings", json={"name": "  "}).status_code == 422
    assert client.get("/api/v1/auth/me").json()["role"] == "admin"
    assert client.get("/api/v1/buildings", headers={"Authorization": "Bearer bad"}).status_code == 401


def test_readings_are_validated_and_summarized(client: TestClient):
    meter_id = create_meter(client)
    reading = {
        "meter_id": meter_id,
        "timestamp_utc": "2026-12-02T06:30:00Z",
        "value": 4.2,
        "source": "manual",
    }
    assert client.post("/api/v1/readings", json={**reading, "value": -1}).status_code == 422
    assert client.post("/api/v1/readings", json={**reading, "meter_id": 999}).status_code == 404
    created = client.post("/api/v1/readings", json=reading)
    assert created.status_code == 201
    assert created.json()["value"] == 4.2
    assert client.post("/api/v1/readings", json=reading).status_code == 409
    assert len(client.get("/api/v1/readings", params={"meter_id": meter_id}).json()) == 1

    summary = client.get("/api/v1/dashboard/summary").json()
    assert summary["electricity_kwh"] == 4.2
    assert summary["water_litres"] == 0
    assert summary["meter_count"] == 1
    points = client.get(
        "/api/v1/dashboard/timeseries", params={"meter_type": "electricity"}
    ).json()
    assert len(points) == 1
    assert points[0]["usage"] == 4.2


def test_readings_can_return_newest_first(client: TestClient):
    meter_id = create_meter(client)
    created_ids = []
    for timestamp in ("2026-12-02T06:30:00Z", "2026-12-02T07:30:00Z"):
        response = client.post(
            "/api/v1/readings",
            json={
                "meter_id": meter_id,
                "timestamp_utc": timestamp,
                "value": 1.0,
                "source": "manual",
            },
        )
        assert response.status_code == 201
        created_ids.append(response.json()["id"])

    oldest_first = client.get("/api/v1/readings", params={"limit": 1}).json()
    newest_first = client.get(
        "/api/v1/readings", params={"order": "desc", "limit": 1}
    ).json()
    assert oldest_first[0]["id"] == created_ids[0]
    assert newest_first[0]["id"] == created_ids[1]


def test_dashboard_groups_hours_and_days_in_ist(client: TestClient):
    meter_id = create_meter(client)
    for timestamp in ("2026-12-02T18:00:00Z", "2026-12-02T19:00:00Z"):
        response = client.post(
            "/api/v1/readings",
            json={
                "meter_id": meter_id,
                "timestamp_utc": timestamp,
                "value": 2.0,
                "source": "manual",
            },
        )
        assert response.status_code == 201

    hourly = client.get(
        "/api/v1/dashboard/timeseries",
        params={"meter_type": "electricity", "interval": "hour"},
    ).json()
    daily = client.get(
        "/api/v1/dashboard/timeseries",
        params={"meter_type": "electricity", "interval": "day"},
    ).json()
    assert [point["usage"] for point in hourly] == [2.0, 2.0]
    assert hourly[0]["timestamp"].startswith("2026-12-02T17:30:00")
    assert hourly[1]["timestamp"].startswith("2026-12-02T18:30:00")
    assert daily[0]["timestamp"].startswith("2026-12-01T18:30:00")
    assert daily[1]["timestamp"].startswith("2026-12-02T18:30:00")


def test_csv_uses_same_ingestion_rules(client: TestClient):
    meter_id = create_meter(client)
    csv_text = (
        "meter_id,timestamp_utc,value,source\n"
        f"{meter_id},2026-12-02T06:30:00Z,2.0,csv\n"
        f"{meter_id},2026-12-02T06:30:00Z,2.0,csv\n"
        f"{meter_id},2026-12-02T07:30:00Z,-1,csv\n"
    )
    response = client.post(
        "/api/v1/readings/upload",
        files={"file": ("readings.csv", csv_text, "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["accepted"] == 1
    assert response.json()["rejected"] == 2
    assert len(client.get("/api/v1/readings").json()) == 1


def test_login_and_role_scopes(client: TestClient):
    first_meter = create_meter(client)
    second_meter = create_meter(client, "Other Building")
    first_unit = client.get("/api/v1/meters").json()[0]["unit_id"]
    second_unit = client.get("/api/v1/meters").json()[1]["unit_id"]
    buildings = client.get("/api/v1/buildings").json()
    first_building = buildings[0]["id"]
    second_building = buildings[1]["id"]

    resident = client.post(
        "/api/v1/users",
        json={
            "name": "Resident",
            "email": "resident@example.test",
            "password": "resident-password",
            "role": "resident",
            "unit_id": first_unit,
        },
    )
    assert resident.status_code == 201
    users = client.get("/api/v1/users")
    assert users.status_code == 200
    assert {user["role"] for user in users.json()} == {"admin", "resident"}
    assert all("password_hash" not in user for user in users.json())
    manager = client.post(
        "/api/v1/users",
        json={
            "name": "Manager",
            "email": "manager@example.test",
            "password": "manager-password",
            "role": "manager",
            "building_id": first_building,
        },
    )
    assert manager.status_code == 201
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "resident@example.test", "password": "wrong"},
    ).status_code == 401

    resident_token = client.post(
        "/api/v1/auth/login",
        json={"email": "resident@example.test", "password": "resident-password"},
    ).json()["access_token"]
    resident_headers = {"Authorization": f"Bearer {resident_token}"}
    assert client.get("/api/v1/auth/me", headers=resident_headers).json()["role"] == "resident"
    assert client.get("/api/v1/users", headers=resident_headers).status_code == 403
    assert client.post(
        "/api/v1/users",
        json={"name": "Forbidden", "email": "forbidden@example.test", "password": "safe-password", "role": "resident", "unit_id": first_unit},
        headers=resident_headers,
    ).status_code == 403
    assert len(client.get("/api/v1/buildings", headers=resident_headers).json()) == 1
    assert len(client.get("/api/v1/meters", headers=resident_headers).json()) == 1
    assert client.post(
        "/api/v1/buildings", json={"name": "Forbidden"}, headers=resident_headers
    ).status_code == 403
    assert client.post(
        "/api/v1/readings/upload",
        files={"file": ("data.csv", "meter_id,timestamp_utc,value,source\n", "text/csv")},
        headers=resident_headers,
    ).status_code == 403
    assert client.post(
        "/api/v1/readings",
        json={
            "meter_id": second_meter,
            "timestamp_utc": "2026-12-02T06:30:00Z",
            "value": 1,
            "source": "manual",
        },
        headers=resident_headers,
    ).status_code == 403

    manager_token = client.post(
        "/api/v1/auth/login",
        json={"email": "manager@example.test", "password": "manager-password"},
    ).json()["access_token"]
    manager_headers = {"Authorization": f"Bearer {manager_token}"}
    manager_users = client.get("/api/v1/users", headers=manager_headers)
    assert manager_users.status_code == 200
    assert [user["email"] for user in manager_users.json()] == ["resident@example.test"]
    assert client.post(
        "/api/v1/users",
        json={"name": "New Resident", "email": "new@example.test", "password": "safe-password", "role": "resident", "unit_id": first_unit},
        headers=manager_headers,
    ).status_code == 201
    assert client.post(
        "/api/v1/users",
        json={"name": "Other Resident", "email": "other@example.test", "password": "safe-password", "role": "resident", "unit_id": second_unit},
        headers=manager_headers,
    ).status_code == 403
    assert client.post(
        "/api/v1/users",
        json={"name": "Forbidden Admin", "email": "admin2@example.test", "password": "safe-password", "role": "admin"},
        headers=manager_headers,
    ).status_code == 403
    assert len(client.get("/api/v1/meters", headers=manager_headers).json()) == 1
    assert client.get(
        "/api/v1/dashboard/summary",
        params={"building_id": second_building},
        headers=manager_headers,
    ).status_code == 403
    assert client.post(
        "/api/v1/readings",
        json={
            "meter_id": first_meter,
            "timestamp_utc": "2026-12-02T06:30:00Z",
            "value": 1,
            "source": "manual",
        },
        headers=manager_headers,
    ).status_code == 201
