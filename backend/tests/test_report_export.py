"""Reading exports include only rows the caller may view."""

import csv
import io

from app.routes.reports import safe_text
from app.routes import reports
from app.security import create_token
from tests.test_api_core import client, create_meter  # noqa: F401 - isolated database fixture


def test_csv_export_filters_dates_and_roles(client):
    first_meter = create_meter(client, "First")
    first_building = client.get("/api/v1/buildings").json()[0]["id"]
    first_unit = client.get("/api/v1/meters").json()[0]["unit_id"]
    second_meter = create_meter(client, "Second")
    for meter_id in (first_meter, second_meter):
        assert client.post("/api/v1/readings", json={
            "meter_id": meter_id, "timestamp_utc": "2026-12-02T07:00:00Z",
            "value": 3, "source": "manual",
        }).status_code == 201
    assert client.post("/api/v1/readings", json={
        "meter_id": first_meter, "timestamp_utc": "2026-12-03T07:00:00Z",
        "value": 4, "source": "manual",
    }).status_code == 201

    params = {"from_date": "2026-12-02", "to_date": "2026-12-02"}
    response = client.get("/api/v1/reports/readings.csv", params=params)
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert len(rows) == 2
    assert {row["building"] for row in rows} == {"First", "Second"}
    assert all(row["timestamp_ist"].startswith("2026-12-02") for row in rows)

    manager = client.post("/api/v1/users", json={
        "name": "Manager", "email": "report-manager@example.test", "password": "safe-password",
        "role": "manager", "building_id": first_building,
    }).json()
    resident = client.post("/api/v1/users", json={
        "name": "Resident", "email": "report-resident@example.test", "password": "safe-password",
        "role": "resident", "unit_id": first_unit,
    }).json()
    for account in (manager, resident):
        headers = {"Authorization": f"Bearer {create_token(account['id'])}"}
        scoped = client.get("/api/v1/reports/readings.csv", params=params, headers=headers)
        assert scoped.status_code == 200
        assert [row["building"] for row in csv.DictReader(io.StringIO(scoped.text))] == ["First"]
        forbidden = client.get("/api/v1/reports/readings.csv", params={
            **params, "building_id": client.get("/api/v1/buildings").json()[1]["id"]
        }, headers=headers)
        assert forbidden.status_code == 403

    assert client.get("/api/v1/reports/readings.csv", params={
        "from_date": "2026-12-03", "to_date": "2026-12-02"
    }).status_code == 422


def test_export_escapes_spreadsheet_formula_names():
    assert safe_text(" =SUM(1,1)") == "' =SUM(1,1)"
    assert safe_text("Regular meter") == "Regular meter"


def test_pdf_download_uses_scoped_readings(client, monkeypatch):
    first_meter = create_meter(client, "First")
    first_building = client.get("/api/v1/buildings").json()[0]["id"]
    second_meter = create_meter(client, "Second")
    for meter_id in (first_meter, second_meter):
        assert client.post("/api/v1/readings", json={
            "meter_id": meter_id, "timestamp_utc": "2026-12-02T07:00:00Z",
            "value": 3, "source": "manual",
        }).status_code == 201
    manager = client.post("/api/v1/users", json={
        "name": "Manager", "email": "pdf-manager@example.test", "password": "safe-password",
        "role": "manager", "building_id": first_building,
    }).json()
    headers = {"Authorization": f"Bearer {create_token(manager['id'])}"}
    params = {"from_date": "2026-12-02", "to_date": "2026-12-02"}

    actual = client.get("/api/v1/reports/summary.pdf", params=params)
    assert actual.status_code == 200
    assert actual.content.startswith(b"%PDF-")
    assert actual.headers["content-type"] == "application/pdf"
    assert 'attachment; filename="sparkwatch-usage-2026-12-02-2026-12-02.pdf"' == actual.headers["content-disposition"]

    seen = {}
    def capture(_from, _to, scope, readings):
        seen["scope"] = scope
        seen["meter_ids"] = [reading.meter_id for reading, _ in readings]
        return b"%PDF-test"
    monkeypatch.setattr(reports, "render_summary_pdf", capture)
    scoped = client.get("/api/v1/reports/summary.pdf", params=params, headers=headers)
    assert scoped.status_code == 200
    assert seen == {"scope": "First", "meter_ids": [first_meter]}
    assert client.get("/api/v1/reports/summary.pdf", params={
        **params, "building_id": client.get("/api/v1/buildings").json()[1]["id"]
    }, headers=headers).status_code == 403
    assert client.get("/api/v1/reports/summary.pdf", params={
        "from_date": "2026-12-03", "to_date": "2026-12-02"
    }).status_code == 422
