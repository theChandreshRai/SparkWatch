"""Check the boundary between P4 CSV files and the backend upload format."""

import csv
import io

import pytest

from simulator import send_readings
from tests.test_api_core import client  # noqa: F401 - isolated API fixture


def test_generated_readings_map_to_backend_upload_format():
    meter_rows = send_readings.read_csv(
        "meters.csv",
        ("meter_id", "building_id", "meter_type", "meter_name", "unit", "unit_name", "wing"),
    )
    assert len(meter_rows) == 36
    meter_ids = {row["meter_id"]: index for index, row in enumerate(meter_rows, start=1)}
    data = send_readings.convert_readings(
        "electricity_readings.csv", meter_ids
    )
    reader = csv.DictReader(io.StringIO(data.decode("utf-8")))
    rows = list(reader)

    assert reader.fieldnames == ["meter_id", "timestamp_utc", "value", "source"]
    assert len(rows) == 12960
    assert len({row["meter_id"] for row in rows}) == 18
    assert {row["source"] for row in rows} == {"simulator"}
    assert len([row for row in rows if row["value"] == "15.0"]) == 1

    batches = list(send_readings.upload_batches(data))
    assert len(batches) == 52
    assert sum(len(list(csv.DictReader(io.StringIO(batch.decode("utf-8"))))) for batch in batches) == 12960


def test_unknown_simulator_meter_is_rejected():
    with pytest.raises(ValueError, match="Unknown meter ID"):
        send_readings.convert_readings("water_readings.csv", {"M002": 12})


def test_water_scenario_has_ten_consecutive_high_readings():
    rows = send_readings.read_csv(
        "water_readings.csv", ("meter_id", "timestamp_utc", "value", "scenario")
    )
    leak = [row for row in rows if row["scenario"] == "constant_flow_possible_leak"]
    assert len(leak) == 10
    assert {row["meter_id"] for row in leak} == {"M022"}
    assert {row["value"] for row in leak} == {"25.0"}


def test_simulator_meter_setup_and_scenarios_reach_dashboard(client, monkeypatch):
    def local_api(path, *, token=None, payload=None, csv_data=None):
        if csv_data is not None:
            response = client.post(
                path, files={"file": ("simulator.csv", csv_data, "text/csv")}
            )
        elif payload is not None:
            response = client.post(path, json=payload)
        else:
            response = client.get(path)
        assert response.status_code < 400, response.text
        return response.json()

    monkeypatch.setattr(send_readings, "api_request", local_api)
    meter_ids = send_readings.prepare_meters("test-token")
    assert len(meter_ids) == 36
    assert client.get("/api/v1/dashboard/summary").json()["meter_count"] == 36

    electricity = send_readings.read_csv(
        "electricity_readings.csv", ("meter_id", "timestamp_utc", "value", "scenario")
    )
    water = send_readings.read_csv(
        "water_readings.csv", ("meter_id", "timestamp_utc", "value", "scenario")
    )
    selected = [row for row in electricity if row["scenario"] == "electricity_spike"]
    selected += [row for row in water if row["scenario"] == "constant_flow_possible_leak"]
    output = io.StringIO()
    writer = csv.DictWriter(
        output, fieldnames=("meter_id", "timestamp_utc", "value", "source")
    )
    writer.writeheader()
    for row in selected:
        writer.writerow({
            "meter_id": meter_ids[row["meter_id"]],
            "timestamp_utc": row["timestamp_utc"],
            "value": row["value"],
            "source": "simulator",
        })
    result = local_api("/api/v1/readings/upload", csv_data=output.getvalue().encode())
    assert result["accepted"] == 11
    assert result["rejected"] == 0

    rules = {alert["rule"] for alert in client.get("/api/v1/alerts").json()}
    assert {"threshold_exceeded", "possible_water_leak"} <= rules
    assert client.get("/api/v1/dashboard/summary").json()["active_alerts"] >= 2
    points = client.get(
        "/api/v1/dashboard/timeseries", params={"meter_type": "electricity"}
    ).json()
    assert points
