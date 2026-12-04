# SparkWatch

Smart energy and water monitoring for campus buildings. The backend accepts interval usage readings: electricity in kWh and water in litres. See the [project plan](docs/SPARKWATCH_PROJECT_PLAN.md) for team ownership and later features.

## Backend quick start (Windows PowerShell)

Install Python and PostgreSQL, then create an empty PostgreSQL database called `sparkwatch_dev`. From the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` with your local database password. Generate a signing secret with `python -c "import secrets; print(secrets.token_hex(32))"` and put the result in `JWT_SECRET`. Never commit `.env` or share a real password.

Create the tables and your first admin account:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_admin --email admin@example.local
```

The admin script asks for a password without showing it. Start the API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. Use `POST /api/v1/auth/login` with the admin email and password, copy the returned `access_token`, and click **Authorize** to enter it. `GET /health` remains public.

Create a building, floor, unit, and meter in that order. Then post a reading using the meter's ID. `GET /api/v1/dashboard/summary` and `/timeseries` show usage totals and chart points. The [API contract](docs/api-contract.md) has request examples and role rules.

`GET /api/v1/insights/forecast?meter_id=1&horizon_days=7` estimates daily usage from that meter's stored readings. Use a meter ID from your own database. The estimate starts after its last recorded day; the website forecast view is still planned.

The API also exposes a bill calculator with caller-supplied tariff slabs, a rule-based insights list, an illustrative carbon estimate, and a wing leaderboard. Their examples and assumptions are in the [API contract](docs/api-contract.md). These results are available in `/docs` and on the website's **Insights & Reports** page. No official campus tariffs or emission factors are bundled.

For optional Gemini recommendations, create a Gemini API key in Google AI Studio and add `GEMINI_API_KEY=...` to the untracked `backend/.env`. Install updated backend requirements and restart Uvicorn. On **Insights & Reports**, click **Generate recommendations**; the app makes one on-demand request using scoped aggregate facts. If Gemini is unavailable or the key is absent, rule-based guidance appears instead. The default model is `gemini-3.5-flash-lite` and can be changed with `GEMINI_MODEL`. Do not put the key in the frontend or commit it. The Gemini project shown as **Free tier / Set up billing** is not linked to a billing account; enabling billing later changes that. See [Google's billing guide](https://aistudio.google.com/docs/billing) for current terms.

## Backend tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use an isolated in-memory database. They do not change your local PostgreSQL data.

## Frontend scaffold

In a second PowerShell terminal, from the repository root:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open the local URL printed by Vite, usually `http://localhost:5173`. PowerShell on this Windows laptop blocks `npm.ps1`, so the commands use `npm.cmd`.

The frontend login, Buildings page, Readings page, Alerts page, Insights & Reports page, dashboard totals, and usage chart use the real backend. Start PostgreSQL and the API before signing in with an account created in the backend (for example, the seeded admin). The token is kept in browser session storage and checked again on refresh; logging out removes it. Refresh the dashboard after saving a reading to see updated totals, chart data, and any new alerts. The frontend client's default API address is `http://127.0.0.1:8000`; copy `frontend/.env.example` to `frontend/.env` if you need a different backend URL. Restart Vite after changing that file.

The Dashboard usage graph now includes a 30-day daily heatmap for the selected resource. Empty heatmap cells mean there were no readings for that day. On **Insights & Reports**, admins and managers can set building electricity or water targets for an IST date range and see progress against stored readings.

An admin can open **Users** in the website sidebar to create other admins, building managers, and residents. A manager can open the same page to create residents in their assigned building and see only those residents. Managers must be assigned a building; residents must be assigned a unit. The backend enforces these permissions on the account API endpoints.

Admins and managers can also assign a meter to a new or existing resident from **Users**. Run `alembic upgrade head` after updating the project so PostgreSQL has the new meter assignment column. Assigned meters and readings are visible to that resident; an unassigned meter remains shared within its unit. Managers can only assign meters in their building.

## Import simulated readings

P4's CSV readings can be imported through the API after starting PostgreSQL and the backend. Follow the commands and CSV mapping in [simulator/README.md](simulator/README.md). They are fake demo readings. Newly accepted readings run the anomaly rules and store alerts; an existing reading is not checked again. Run `alembic upgrade head` before starting the updated backend so the alerts table exists. You can inspect stored results at `GET /api/v1/alerts` in `/docs` or on the website Alerts page.

The expanded simulator defines 36 meters and 25,920 hourly readings over 30 days. Importing its CSVs through `simulator/send_readings.py` creates missing demo buildings, units, and meters, then uploads readings in 250-row batches. The [demo walkthrough](docs/demo-script.md) checks the meter count, heatmap, alerts, and a target.

To generate a fresh 30-day demo and import it, keep PostgreSQL and the backend running. In a separate PowerShell terminal at the `SparkWatch` repository root, run these commands **in order**:

```powershell
.\backend\.venv\Scripts\python.exe .\simulator\generate_readings.py
.\backend\.venv\Scripts\python.exe .\simulator\send_readings.py --email admin@example.local
```

Replace the email with your local **admin** email; the sender prompts for its password. The generator rewrites the tracked `sample_data/electricity_readings.csv` and `sample_data/water_readings.csv`, so review those changes before committing. The sender reuses existing demo meters and rejects readings already stored for the same meter and timestamp; accepted rows are the new ones. Refresh the website after import. **Meters Reporting** counts meters whose latest reading is within two hours, so run the simulator shortly before demonstrating that card. The generated hourly data ends at the previous whole hour, and rerunning it in the same hour may produce only duplicate latest readings. See [simulator/README.md](simulator/README.md) for the CSV mapping and details.
