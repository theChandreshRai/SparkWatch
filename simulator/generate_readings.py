
"""Generate 30 days of hourly readings for the 36 demo meters."""

import csv
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "sample_data"
DAYS = 30
IST = ZoneInfo("Asia/Kolkata")
random_generator = random.Random(42)

with (DATA_DIR / "meters.csv").open(newline="", encoding="utf-8-sig") as file:
    meters = list(csv.DictReader(file))

start_time = datetime.now(timezone.utc).replace(
    minute=0, second=0, microsecond=0
) - timedelta(days=DAYS)
electricity_rows = []
water_rows = []

for day in range(DAYS):
    for hour in range(24):
        timestamp = start_time + timedelta(days=day, hours=hour)
        timestamp_text = timestamp.isoformat().replace("+00:00", "Z")
        night = 0 <= timestamp.astimezone(IST).hour < 5
        weekend = timestamp.astimezone(IST).weekday() >= 5

        for meter in meters:
            meter_id = meter["meter_id"]
            meter_number = int(meter_id[1:])
            meter_type = meter["meter_type"]
            building_factor = (0.72 if weekend else 1.0) if meter["building_id"] == "B001" else (1.1 if weekend else 1.0)
            daily_factor = building_factor * (1.0 + 0.08 * math.sin(day / 3))
            if meter_type == "electricity":
                baseline = 0.3 if night else 2.0 + (meter_number % 5) * 0.25
                value = (baseline + random_generator.uniform(0.0, 1.5)) * daily_factor
                scenario = "overnight_usage" if night else "normal"
                if meter_id == "M005" and day == DAYS - 9 and hour == 14:
                    value, scenario = 15.0, "electricity_spike"
                electricity_rows.append([meter_id, timestamp_text, round(value, 2), scenario])
            elif meter_type == "water":
                baseline = 2.0 if night else 9.0 + (meter_number % 5)
                value = (baseline + random_generator.uniform(0.0, 8.0)) * daily_factor
                scenario = "normal"
                if meter_id == "M022" and day == DAYS - 8 and 0 <= hour < 10:
                    value, scenario = 25.0, "constant_flow_possible_leak"
                water_rows.append([meter_id, timestamp_text, round(value, 2), scenario])
            else:
                raise ValueError(f"Unknown meter type: {meter_type}")


# Save electricity readings
with open(DATA_DIR / "electricity_readings.csv",
          "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow([
        "meter_id", "timestamp_utc", "value", "scenario"
    ])
    writer.writerows(electricity_rows)


# Save water readings
with open(DATA_DIR / "water_readings.csv",
          "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow([
        "meter_id", "timestamp_utc", "value", "scenario"
    ])
    writer.writerows(water_rows)

print("Simulator completed successfully!")
print("Electricity readings:", len(electricity_rows))
print("Water readings:", len(water_rows))
print("CSV files saved in:", DATA_DIR)
