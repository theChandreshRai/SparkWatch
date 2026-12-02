
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Same random seed = repeatable demo data
random.seed(42)

# Project folders
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "sample_data"

# Generate 14 days of hourly readings
DAYS = 14
INTERVAL_HOURS = 1

start_time = datetime.now(timezone.utc).replace(
    minute=0, second=0, microsecond=0
) - timedelta(days=DAYS)

electricity_rows = []
water_rows = []

for day in range(DAYS):
    for hour in range(24):
        timestamp = start_time + timedelta(
            days=day, hours=hour
        )
        timestamp_text = timestamp.isoformat().replace("+00:00", "Z")

        # Generate readings for both buildings
        for building_number in range(1, 3):

            # Electricity meter
            meter_id = f"M00{(building_number - 1) * 2 + 1}"

            if 0 <= hour <= 5:
                electricity = random.uniform(0.3, 1.0)
                scenario = "overnight_usage"
            else:
                electricity = random.uniform(2.0, 5.0)
                scenario = "normal"

            # Add one clearly labelled electricity spike
            if day == 5 and hour == 14 and building_number == 1:
                electricity = 15.0
                scenario = "electricity_spike"

            electricity_rows.append([
                meter_id, timestamp_text,
                round(electricity, 2), scenario
            ])

            # Water meter
            water_meter_id = f"M00{(building_number - 1) * 2 + 2}"

            if building_number == 2:
                water = 8.0
                water_scenario = "constant_flow_possible_leak"
            else:
                water = random.uniform(10.0, 30.0)
                water_scenario = "normal"

            water_rows.append([
                water_meter_id, timestamp_text,
                round(water, 2), water_scenario
            ])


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
