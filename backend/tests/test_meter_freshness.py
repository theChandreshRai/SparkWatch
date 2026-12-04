"""A meter is reporting only when a recent reading exists."""

from datetime import datetime, timedelta, timezone

from tests.test_api_core import client, create_meter  # noqa: F401 - isolated database fixture


def test_meter_freshness_distinguishes_missing_stale_and_recent(client):
    meter_id = create_meter(client)
    meter = client.get("/api/v1/meters").json()[0]
    assert meter["id"] == meter_id
    assert meter["reporting_status"] == "no_data"
    assert meter["last_reading_utc"] is None

    old_time = datetime.now(timezone.utc) - timedelta(days=1)
    response = client.post("/api/v1/readings", json={
        "meter_id": meter_id, "timestamp_utc": old_time.isoformat(),
        "value": 2, "source": "manual",
    })
    assert response.status_code == 201
    meter = client.get("/api/v1/meters").json()[0]
    assert meter["reporting_status"] == "stale"
    assert meter["last_reading_utc"] is not None

    recent_time = datetime.now(timezone.utc) - timedelta(minutes=5)
    response = client.post("/api/v1/readings", json={
        "meter_id": meter_id, "timestamp_utc": recent_time.isoformat(),
        "value": 3, "source": "manual",
    })
    assert response.status_code == 201
    assert client.get("/api/v1/meters").json()[0]["reporting_status"] == "recent"
