# Import simulated readings

This demo uses fake electricity and water usage. The simulator does not connect to physical meters.

## Before running

Start PostgreSQL and the FastAPI backend, apply migrations, and create an admin account as described in the root README. The frontend is optional during import, but start it to view the results.

From the `SparkWatch` repository root in PowerShell:

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Keep the backend terminal open. In a second PowerShell terminal, from the repository root, run:

```powershell
cd backend
.\.venv\Scripts\python.exe ..\simulator\send_readings.py --email admin@example.local
```

Replace the email with your local backend admin email. The script asks for the password without displaying it. It signs in to `http://127.0.0.1:8000`, creates or reuses the demo buildings, floors, units, and meters, and imports both CSV reading files through the same API used by manual entry. It prints the mapping from labels such as `M001` to database meter IDs, followed by accepted and rejected row counts.

Open or refresh the website **Buildings**, **Readings**, and **Alerts** pages. The **Dashboard** monthly chart shows the supplied historical readings. Today's cards remain zero unless readings from today have been imported or entered. Newly accepted readings run anomaly detection; readings stored before alert integration are not checked again.

You may regenerate readings ending near the current time before importing:

```powershell
cd ..
.\backend\.venv\Scripts\python.exe simulator\generate_readings.py
```

This regenerates the tracked `sample_data/electricity_readings.csv` and `sample_data/water_readings.csv` files. Review those changes before your next commit; the import command itself does not edit them.

## CSV mapping

`sample_data/buildings.csv` maps labels `B001` and `B002` to building names. `sample_data/meters.csv` maps labels `M001`–`M004` to a building, meter type, and meter name. The import script creates one `Simulation` floor and one `Main Meter Unit` per building, then creates the listed meters there.

The generated readings files use `meter_id,timestamp_utc,value,scenario`. The backend upload expects `meter_id,timestamp_utc,value,source` with a numeric meter ID. The import script translates the label to the numeric ID, sets `source=simulator`, and drops the descriptive `scenario` column. Anomaly detection uses the numeric readings rather than trusting the scenario label. The 15 kWh electricity spike exceeds the current 12 kWh demo threshold. The labelled 8-litre constant-flow example is below the current 20-litre persistent-flow threshold and does not create a leak alert as written.

Running the import again against the same database and timestamps is safe: duplicate meter and timestamp pairs are rejected and counted. No password or API token is written to a file.
