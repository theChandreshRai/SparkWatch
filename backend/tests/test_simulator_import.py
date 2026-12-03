"""Check the boundary between P4 CSV files and the backend upload format."""

import csv
import io

import pytest

from simulator import send_readings


def test_generated_readings_map_to_backend_upload_format():
    data = send_readings.convert_readings(
        "electricity_readings.csv", {"M001": 11, "M003": 13}
    )
    reader = csv.DictReader(io.StringIO(data.decode("utf-8")))
    rows = list(reader)

    assert reader.fieldnames == ["meter_id", "timestamp_utc", "value", "source"]
    assert len(rows) == 672
    assert {row["meter_id"] for row in rows} == {"11", "13"}
    assert {row["source"] for row in rows} == {"simulator"}


def test_unknown_simulator_meter_is_rejected():
    with pytest.raises(ValueError, match="Unknown meter ID"):
        send_readings.convert_readings("water_readings.csv", {"M002": 12})
