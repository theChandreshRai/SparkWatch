"""Import P4's generated CSV readings through the SparkWatch API."""

import argparse
import csv
import io
import json
from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4


DATA_DIR = Path(__file__).resolve().parent.parent / "sample_data"
API_URL = "http://127.0.0.1:8000"
UPLOAD_BATCH_SIZE = 250


def api_request(path, *, token=None, payload=None, csv_data=None):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif csv_data is not None:
        boundary = uuid4().hex
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="simulator.csv"\r\n'
            "Content-Type: text/csv\r\n\r\n"
        ).encode("utf-8") + csv_data + f"\r\n--{boundary}--\r\n".encode("utf-8")
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"

    request = Request(API_URL + path, data=body, headers=headers)
    try:
        with urlopen(request, timeout=120) as response:
            return json.load(response)
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"API returned {error.code} for {path}: {detail}") from error
    except URLError as error:
        raise RuntimeError(f"Cannot reach {API_URL}; start the backend first") from error


def read_csv(name, expected_columns):
    with (DATA_DIR / name).open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if set(reader.fieldnames or []) != set(expected_columns):
            raise ValueError(f"{name} must have columns: {', '.join(expected_columns)}")
        return list(reader)


def ensure_item(token, list_path, create_path, fields, payload):
    for item in api_request(list_path, token=token):
        if all(item.get(key) == value for key, value in fields.items()):
            return item
    return api_request(create_path, token=token, payload=payload)


def prepare_meters(token):
    building_rows = read_csv("buildings.csv", ("building_id", "building_name", "building_type"))
    meter_rows = read_csv(
        "meters.csv",
        ("meter_id", "building_id", "meter_type", "meter_name", "unit", "unit_name", "wing"),
    )
    floor_by_building = {}

    for row in building_rows:
        name = row["building_name"].strip()
        building = ensure_item(
            token, "/api/v1/buildings", "/api/v1/buildings",
            {"name": name}, {"name": name},
        )
        floor = ensure_item(
            token, f"/api/v1/floors?{urlencode({'building_id': building['id']})}",
            "/api/v1/floors", {"label": "Simulation"},
            {"building_id": building["id"], "label": "Simulation"},
        )
        floor_by_building[row["building_id"]] = floor["id"]

    meter_ids = {}
    unit_ids = {}
    for row in meter_rows:
        floor_id = floor_by_building.get(row["building_id"])
        if floor_id is None:
            raise ValueError(f"Unknown building ID in meters.csv: {row['building_id']}")
        unit_name = row["unit_name"].strip()
        if not unit_name:
            raise ValueError(f"Missing unit name for {row['meter_id']}")
        unit_key = (floor_id, unit_name)
        if unit_key not in unit_ids:
            unit = ensure_item(
                token, f"/api/v1/units?{urlencode({'floor_id': floor_id})}",
                "/api/v1/units", {"name": unit_name},
                {"floor_id": floor_id, "name": unit_name, "wing": row["wing"].strip() or None},
            )
            unit_ids[unit_key] = unit["id"]
        unit_id = unit_ids[unit_key]
        meter_type = row["meter_type"]
        if meter_type not in ("electricity", "water"):
            raise ValueError(f"Unknown meter type: {meter_type}")
        label = row["meter_name"].strip()
        meter = ensure_item(
            token, "/api/v1/meters", "/api/v1/meters",
            {"unit_id": unit_id, "meter_type": meter_type, "label": label},
            {"unit_id": unit_id, "meter_type": meter_type, "label": label},
        )
        if not meter["active"]:
            raise ValueError(f"Simulator meter {row['meter_id']} is inactive")
        meter_ids[row["meter_id"]] = meter["id"]
        print(f"{row['meter_id']} -> database meter {meter['id']} ({label})")
    return meter_ids


def convert_readings(name, meter_ids):
    rows = read_csv(name, ("meter_id", "timestamp_utc", "value", "scenario"))
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=("meter_id", "timestamp_utc", "value", "source"), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        meter_id = meter_ids.get(row["meter_id"])
        if meter_id is None:
            raise ValueError(f"Unknown meter ID in {name}: {row['meter_id']}")
        writer.writerow({
            "meter_id": meter_id,
            "timestamp_utc": row["timestamp_utc"],
            "value": row["value"],
            "source": "simulator",
        })
    return output.getvalue().encode("utf-8")


def upload_batches(csv_data, batch_size=UPLOAD_BATCH_SIZE):
    """Keep each API request small enough for the CSV upload endpoint."""
    reader = csv.DictReader(io.StringIO(csv_data.decode("utf-8")))
    fieldnames = ("meter_id", "timestamp_utc", "value", "source")
    batch = []
    for row in reader:
        batch.append(row)
        if len(batch) == batch_size:
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(batch)
            yield output.getvalue().encode("utf-8")
            batch = []
    if batch:
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(batch)
        yield output.getvalue().encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description="Send generated SparkWatch readings to the local API")
    parser.add_argument("--email", required=True, help="Email of an existing backend admin")
    args = parser.parse_args()
    password = getpass("Admin password: ")
    login = api_request(
        "/api/v1/auth/login",
        payload={"email": args.email.strip().lower(), "password": password},
    )
    token = login["access_token"]
    user = api_request("/api/v1/auth/me", token=token)
    if user["role"] != "admin":
        raise RuntimeError("An admin account is required to create demo meters")

    meter_ids = prepare_meters(token)
    files = {
        name: convert_readings(name, meter_ids)
        for name in ("electricity_readings.csv", "water_readings.csv")
    }
    for name, csv_data in files.items():
        accepted = rejected = 0
        sample_errors = []
        for batch in upload_batches(csv_data):
            result = api_request("/api/v1/readings/upload", token=token, csv_data=batch)
            accepted += result["accepted"]
            rejected += result["rejected"]
            sample_errors.extend(result["errors"][: max(0, 3 - len(sample_errors))])
        print(f"{name}: {accepted} accepted, {rejected} rejected")
        for error in sample_errors:
            print(f"  line {error['line']}: {error['error']}")
    print("Open or refresh the website Dashboard, Readings, and Alerts pages.")


if __name__ == "__main__":
    main()
