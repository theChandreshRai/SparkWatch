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
    meter_rows = read_csv("meters.csv", ("meter_id", "building_id", "meter_type", "meter_name", "unit"))
    unit_by_building = {}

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
        unit = ensure_item(
            token, f"/api/v1/units?{urlencode({'floor_id': floor['id']})}",
            "/api/v1/units", {"name": "Main Meter Unit"},
            {"floor_id": floor["id"], "name": "Main Meter Unit", "wing": None},
        )
        unit_by_building[row["building_id"]] = unit["id"]

    meter_ids = {}
    for row in meter_rows:
        unit_id = unit_by_building.get(row["building_id"])
        if unit_id is None:
            raise ValueError(f"Unknown building ID in meters.csv: {row['building_id']}")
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
        result = api_request(
            "/api/v1/readings/upload", token=token,
            csv_data=csv_data,
        )
        print(f"{name}: {result['accepted']} accepted, {result['rejected']} rejected")
        for error in result["errors"][:3]:
            print(f"  line {error['line']}: {error['error']}")
    print("Open or refresh the website Readings and Dashboard pages to see stored data.")


if __name__ == "__main__":
    main()
