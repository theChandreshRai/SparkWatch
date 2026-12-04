"""AI recommendations must use only the caller's aggregate facts."""

from datetime import datetime, timedelta, timezone

from app.routes import insights
from app.security import create_token
from tests.test_api_core import client, create_meter  # noqa: F401 - isolated database fixture


def _save_reading(client, meter_id, days_ago, value):
    timestamp = (datetime.now(timezone.utc) - timedelta(days=days_ago)).replace(microsecond=0)
    response = client.post("/api/v1/readings", json={
        "meter_id": meter_id,
        "timestamp_utc": timestamp.isoformat(),
        "value": value,
        "source": "manual",
    })
    assert response.status_code == 201


def test_recommendations_are_role_scoped_and_aggregate_only(client, monkeypatch):
    first_meter = create_meter(client, "First")
    first_building = client.get("/api/v1/buildings").json()[0]["id"]
    first_unit = client.get("/api/v1/meters").json()[0]["unit_id"]
    second_meter = create_meter(client, "Second")
    second_building = client.get("/api/v1/buildings").json()[1]["id"]
    _save_reading(client, first_meter, 1, 2.0)
    _save_reading(client, second_meter, 1, 5.0)

    manager = client.post("/api/v1/users", json={
        "name": "Manager", "email": "ai-manager@example.test", "password": "safe-password",
        "role": "manager", "building_id": first_building,
    }).json()
    resident = client.post("/api/v1/users", json={
        "name": "Resident", "email": "ai-resident@example.test", "password": "safe-password",
        "role": "resident", "unit_id": first_unit,
    }).json()
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    sent_facts = []

    def fake_gemini(facts):
        sent_facts.append(facts)
        return [{"title": "Review usage", "action": "Check recent meter readings for changes."}]

    monkeypatch.setattr(insights, "generate_gemini_recommendations", fake_gemini)
    endpoint = "/api/v1/insights/recommendations"
    admin = client.post(endpoint, json={"period_days": 7}).json()
    assert admin["source"] == "gemini"
    assert admin["summary"]["electricity_kwh"] == 7.0
    assert admin["current_reading_count"] == 2

    for account, expected_scope in ((manager, "First"), (resident, "Your permitted meters")):
        headers = {"Authorization": f"Bearer {create_token(account['id'])}"}
        response = client.post(endpoint, json={"period_days": 7}, headers=headers)
        assert response.status_code == 200
        result = response.json()
        assert result["scope"] == expected_scope
        assert result["summary"]["electricity_kwh"] == 2.0
        assert result["current_reading_count"] == 1
        assert sent_facts[-1]["summary"]["electricity_kwh"] == 2.0
        assert "First" not in str(sent_facts[-1])
        assert "Resident" not in str(sent_facts[-1])
        assert "meter_id" not in str(sent_facts[-1])
        assert client.post(endpoint, json={
            "period_days": 7, "building_id": second_building,
        }, headers=headers).status_code == 403

    assert client.post(endpoint, json={"period_days": 31}).status_code == 422
    assert client.post(endpoint, json={"period_days": 7}, headers={
        "Authorization": "Bearer invalid",
    }).status_code == 401


def test_recommendations_use_rule_fallback_when_key_missing_or_provider_fails(client, monkeypatch):
    meter_id = create_meter(client, "Fallback")
    endpoint = "/api/v1/insights/recommendations"
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    empty = client.post(endpoint, json={}).json()
    assert empty["source"] == "rules"
    assert empty["recommendations"][0]["title"] == "Add readings first"

    _save_reading(client, meter_id, 1, 2.0)
    missing = client.post(endpoint, json={}).json()
    assert missing["source"] == "rules"
    assert "not configured" in missing["notice"]

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    def fail(_facts):
        raise TimeoutError("provider unavailable")
    monkeypatch.setattr(insights, "generate_gemini_recommendations", fail)
    unavailable = client.post(endpoint, json={}).json()
    assert unavailable["source"] == "rules"
    assert "unavailable" in unavailable["notice"]
    assert unavailable["recommendations"]
