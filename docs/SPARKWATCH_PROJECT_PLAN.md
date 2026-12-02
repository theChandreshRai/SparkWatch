# SparkWatch — Complete Team Project Plan

> **Project:** SparkWatch: Smart Energy and Water Monitoring for Campus Buildings  
> **Team:** DDW (4 people)  
> **Tagline:** See every unit. Save every drop.  
> **Source:** `DDW_abs.pdf` (project abstract). This document is an *implementation proposal*, not a claim that the abstract already specifies every endpoint or formula.

## 0. Read this first

SparkWatch is a web application that collects campus electricity and water meter readings, shows usage charts, detects unusual consumption, estimates bills, and helps people save resources. The abstract additionally proposes role-based access, forecasts, a simulator with WebSockets, carbon scores, eco-challenges and an AI assistant.

**Build order matters:** Start with a simple working application. Do not try to build all advanced features on day one. No real physical meters are required: we will use manually entered data, CSV files, and simulated readings. We must label simulated data clearly. Do not claim that a simulator represents actual campus usage.

### Simple mental model

1. **Frontend (React):** What a user sees and clicks in their browser.
2. **Backend (FastAPI):** Receives requests, validates data, checks permissions and calculates results.
3. **Database (PostgreSQL):** Saves users, buildings, meters and readings persistently.
4. **Analytics (Python):** Turns readings into statistics, alerts and forecasts.
5. **Simulator:** Generates fake-but-plausible meter readings for demonstrations.
6. **Git/GitHub:** Git records changes; GitHub hosts a shared copy of the code.

```text
Browser (React + Tailwind + Chart.js)
           | HTTPS REST / WebSocket
           v
FastAPI (authentication, API routes, validation)
      |                    |
      v                    v
PostgreSQL          Analytics Python modules
      ^                    ^
      |                    |
      +---- Meter simulator / CSV / manual form
```

## 1. Roles and workloads

Assign the roles based on confidence, not roll number. Suggested ownership:

| Person | Workload | Role | Owns primarily | Deliverable |
|---|---|---|---|---|
| **P1 — Team lead / stronger coder** | HEAVY | Backend, database, auth, integration | `backend/app/`, database migrations, root setup | Reliable API, storage, authentication, integrated app |
| **P2 — stronger coder** | HEAVY | Data analytics, ML, AI | `backend/analytics/`, analytics tests | Alert rules, forecasts, bill calculations, AI summaries |
| **P3 — Frontend contributor** | Focused scope | Dashboard frontend | `frontend/src/pages/`, `frontend/src/components/` | Clear pages, forms, charts using predefined API |
| **P4 — Simulator contributor** | Focused scope | Simulator, demo data, sustainability display, docs | `simulator/`, `sample_data/`, `docs/`, selected frontend components | Sample data, demo script, simulator, leaderboard/carbon UI |

**Fairness note:** P1 will have the biggest integration responsibility. P3 has a focused scope: use starter components and avoid writing complex application state or authentication logic. P4 should not implement WebSocket infrastructure: P1 owns the backend WebSocket endpoint; P4 only generates/sends readings. P2 owns the carbon/billing formulas; P4 displays results from the API.

### Explicit boundaries (avoid merge conflicts)

- P1 owns `backend/app/**`, `backend/alembic/**`, `backend/tests/**` (except analytics-specific tests), root config and deployment. P1 creates the common React scaffold, router, API client and authentication wrapper once.
- P2 owns `backend/analytics/**` and `backend/tests/test_analytics_*.py`. P2 should not edit API routes directly: P1 exposes analytics functions through routes.
- P3 owns `frontend/src/pages/**` and `frontend/src/components/dashboard/**` plus `frontend/src/components/common/**` after P1 scaffolds the app.
- P4 owns `simulator/**`, `sample_data/**`, `docs/**`, `frontend/src/components/sustainability/**`. P4 should not edit database schemas or shared API clients.
- Shared changes require a small GitHub issue or team message and review from the owner.

## 2. Recommended repository tree

**Exact names below are the agreed starting structure.** `__init__.py` makes a Python directory importable. Files ending in `.jsx` contain React UI components. `.env.example` documents settings without containing secrets.

```text
sparkwatch/
├── README.md                         # P1: short project introduction + quick start
├── SPARKWATCH_PROJECT_PLAN.md        # Shared: this document
├── .gitignore                        # P1: exclude secrets and generated files
├── .env.example                      # P1: example variables, NO real secrets
├── docker-compose.yml                # P1: PostgreSQL for local development
├── .github/
│   └── workflows/
│       └── ci.yml                    # P1: run tests/build on pull requests (later)
├── backend/
│   ├── requirements.txt              # P1: pinned Python dependencies
│   ├── alembic.ini                    # P1: migrations config (later)
│   ├── alembic/                       # P1: database migration scripts
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                     # P1: FastAPI entry point
│   │   ├── config.py                   # P1: read environment variables
│   │   ├── database.py                 # P1: PostgreSQL connection/session
│   │   ├── models.py                   # P1: database tables
│   │   ├── schemas.py                  # P1: request/response validation
│   │   ├── security.py                 # P1: password hashing + JWT
│   │   ├── dependencies.py             # P1: current user / role checks
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                  # P1: login and current-user endpoint
│   │   │   ├── buildings.py             # P1: buildings, floors, units
│   │   │   ├── meters.py                # P1: meter setup
│   │   │   ├── readings.py              # P1: entry, CSV upload, history
│   │   │   ├── dashboard.py             # P1: usage summaries for P3
│   │   │   ├── alerts.py                # P1: routes calling P2's functions
│   │   │   ├── insights.py              # P1: routes calling P2's functions
│   │   │   ├── sustainability.py        # P1: score/leaderboard routes
│   │   │   └── stream.py                # P1: WebSocket endpoint (later)
│   │   └── services/
│   │       ├── ingestion.py             # P1: shared validation + storage path
│   │       └── reporting.py             # P1: database aggregation
│   ├── analytics/                      # P2 exclusively
│   │   ├── __init__.py
│   │   ├── contracts.py                 # P2: documented input/output structures
│   │   ├── anomaly_rules.py             # P2: thresholds, z-score, night use, leaks
│   │   ├── isolation_forest.py          # P2: optional advanced anomaly model
│   │   ├── forecast.py                  # P2: baseline, regression/Holt-Winters
│   │   ├── billing.py                   # P2: configurable slab tariffs
│   │   ├── carbon.py                    # P2: configurable CO2 conversion and grade
│   │   ├── leaderboard.py               # P2: wing comparison logic
│   │   └── ai_insights.py               # P2: safe aggregated-data LLM prompts
│   └── tests/
│       ├── test_api_health.py           # P1
│       ├── test_readings.py             # P1
│       ├── test_auth.py                 # P1
│       ├── test_analytics_rules.py      # P2
│       ├── test_analytics_forecast.py   # P2
│       └── test_analytics_billing.py    # P2
├── frontend/
│   ├── package.json                    # P1 creates with Vite
│   ├── index.html                      # Vite scaffold
│   ├── vite.config.js                  # Vite scaffold/config
│   ├── .env.example                    # VITE_API_BASE_URL
│   └── src/
│       ├── main.jsx                    # P1 scaffold
│       ├── App.jsx                     # P1 router + shared layout
│       ├── index.css                   # P1 Tailwind setup
│       ├── api/
│       │   └── client.js                # P1 centralized fetch wrapper
│       ├── auth/
│       │   └── AuthProvider.jsx         # P1 login state and protected routes
│       ├── pages/                      # P3
│       │   ├── LoginPage.jsx
│       │   ├── DashboardPage.jsx
│       │   ├── BuildingsPage.jsx
│       │   ├── ReadingsPage.jsx
│       │   ├── AlertsPage.jsx
│       │   └── ReportsPage.jsx
│       ├── components/
│       │   ├── common/                 # P3
│       │   │   ├── Sidebar.jsx
│       │   │   ├── Navbar.jsx
│       │   │   ├── LoadingState.jsx
│       │   │   └── ErrorMessage.jsx
│       │   ├── dashboard/              # P3
│       │   │   ├── StatCard.jsx
│       │   │   ├── UsageChart.jsx
│       │   │   ├── ReadingForm.jsx
│       │   │   └── AlertList.jsx
│       │   └── sustainability/         # P4
│       │       ├── CarbonScoreCard.jsx
│       │       ├── LeaderboardTable.jsx
│       │       └── SavingsTargetCard.jsx
│       └── utils/
│           └── format.js               # P1: formatting helpers
├── simulator/                         # P4
│   ├── README.md
│   ├── generate_readings.py            # P4: generate realistic-looking demo CSV
│   ├── send_readings.py                # P4: POST readings to P1 API
│   └── config.example.json            # P4: demo meter IDs and interval
├── sample_data/                       # P4
│   ├── buildings.csv
│   ├── meters.csv
│   ├── electricity_readings.csv
│   └── water_readings.csv
└── docs/                              # P4 (P1 reviews technical accuracy)
    ├── setup-windows.md
    ├── api-contract.md                  # P1 initially writes; P4 formats/maintains
    ├── demo-script.md
    ├── screenshots/                    # Screenshots of actual running app
    └── known-limitations.md
```

**Start lean:** The tree is the planned end state. Create directories and files only when needed; do not waste a day making empty files. If using `create-vite`, generated Vite files are expected. Add an `__init__.py` in Python packages as appropriate.

## 3. Shared database design (P1)

All data models must be agreed before parallel implementation.

| Table | Key fields | Why |
|---|---|---|
| `users` | id, name, email (unique), password_hash, role, unit_id (nullable) | Identity and permissions |
| `buildings` | id, name | Hostel/academic building |
| `floors` | id, building_id, label | Floors in a building |
| `units` | id, floor_id, name, wing | Rooms/wings/sections |
| `meters` | id, unit_id, meter_type (`electricity`/`water`), label, active | Meter inventory |
| `readings` | id, meter_id, timestamp_utc, value, source | Measurements |
| `alerts` | id, meter_id, reading_id (nullable), rule, severity, message, created_at, status | Detected anomalies |
| `targets` | id, building_id, meter_type, period_start, period_end, target_usage | Savings goals |

**Crucial reading convention:** For MVP, `readings.value` means **usage during the interval**, NOT cumulative meter counter. Electricity is in `kWh`; water is in `litres`. Each reading has an explicit UTC timestamp. Later, if cumulative counters are imported, convert them to nonnegative interval differences first and handle resets/rollovers. Never mix units or cumulative values with interval usage.

MVP roles: `resident`, `manager`, `admin`. A resident can see their assigned unit; managers can see authorized buildings; admins can manage all. For the first local demo, seed one user of each role; never commit real passwords. Passwords must be hashed and tokens validated on the server.

## 4. API contract: freeze before working independently

**All routes below are proposed implementation choices** (not endpoints specified by the abstract). Prefix: `/api/v1`. JSON timestamps use ISO-8601 UTC (e.g. `2026-12-02T06:30:00Z`). Document sample errors and role requirements in `docs/api-contract.md`.

| Method | Endpoint | Input | Output | Owner |
|---|---|---|---|---|
| GET | `/health` | none | `{ "status": "ok" }` | P1 |
| POST | `/api/v1/auth/login` | email, password | access_token, token_type | P1 |
| GET | `/api/v1/auth/me` | Bearer JWT | user profile and role | P1 |
| GET | `/api/v1/buildings` | optional filters | buildings list | P1 |
| GET | `/api/v1/meters` | building_id optional | meters list | P1 |
| POST | `/api/v1/readings` | meter_id, timestamp_utc, value, source | saved reading | P1 |
| POST | `/api/v1/readings/upload` | validated CSV file | accepted/rejected counts and errors | P1 |
| GET | `/api/v1/readings` | meter_id, from, to | filtered readings | P1 |
| GET | `/api/v1/dashboard/summary` | building_id, from, to | total electricity_kwh, water_litres, meter_count, active_alerts | P1 |
| GET | `/api/v1/dashboard/timeseries` | meter_type, building_id, interval, from, to | `[{"timestamp":"...","usage":12.5}]` | P1 |
| GET | `/api/v1/alerts` | status, building_id | alerts list | P1+P2 |
| GET | `/api/v1/insights/forecast` | meter_id, horizon_days | forecast and method | P1+P2 |
| POST | `/api/v1/insights/bill-estimate` | meter_type, usage, tariff_config | estimated cost | P1+P2 |
| GET | `/api/v1/sustainability/leaderboard` | building_id, period | ranked wing scores | P1+P2 |
| GET | `/api/v1/sustainability/carbon` | building_id, period | emissions_kg, grade, assumptions | P1+P2 |
| WS | `/ws/readings` | authenticated connection | live reading events | P1 (phase 3) |
| POST | `/api/v1/insights/ask` | question + permitted scope | answer based on aggregated data | P1+P2 (phase 4) |

### Contract examples

**Create a reading** (for P4 simulator and P3 form):

```json
{
  "meter_id": 12,
  "timestamp_utc": "2026-12-02T06:30:00Z",
  "value": 4.2,
  "source": "simulator"
}
```

**Usage chart response** (for P3):

```json
[
  { "timestamp": "2026-12-01T00:00:00Z", "usage": 22.4 },
  { "timestamp": "2026-12-02T00:00:00Z", "usage": 25.1 }
]
```

The chart's meter type determines whether the values mean kWh or litres. Backend must reject unknown meters, invalid dates, NaN/negative values, unauthorized access and invalid CSV headers. Define duplicate behavior explicitly (suggested: reject exact meter+timestamp duplicates and report them). All three ingestion methods must call **the same ingestion service**, so no input bypasses validation or anomaly checks. The abstract describes checking readings before storing them; for MVP, validate first, evaluate anomaly rules, then persist reading and alerts atomically in a database transaction.

### Mock-first workflow

P1 writes `docs/api-contract.md` and provides static JSON fixtures. P3 can create UI against fixtures before the backend is complete. P4 can generate CSV files without database access. P2 can test functions against Python lists/DataFrames before API integration. Switch to real API only after P1 confirms each route works in `/docs`.

## 5. Person-by-person detailed tasks

### P1 — Backend, database, security and integration (HEAVY)

**Learn first:** Python virtual environments, basic HTTP GET/POST, JSON, FastAPI, Pydantic, SQL tables/foreign keys, Git branches, JWT basics. Learn enough React/Vite to scaffold; P3 owns page design.

**Task order:**

1. Create GitHub repo and base `.gitignore`, README, Python requirements, React Vite scaffold.
2. Start local PostgreSQL (Docker Compose preferred) and configure environment variables.
3. Create models and migrations for buildings, floors, units, meters, users and readings.
4. Add `/health`, seed script/demo users, and simple list endpoints.
5. Implement reading validation, CSV upload and common ingestion service.
6. Implement aggregated dashboard endpoints (sum interval usage by date and scope).
7. Add hashed passwords, JWT login and server-side role checks (do not rely on hidden frontend buttons for security).
8. Connect P2's analytics modules, returning stable response formats.
9. Integrate P3's pages and P4's simulator, then add live WebSockets and deployment.

**Definition of done:** Backend starts from README instructions; API documentation loads; tests pass; invalid input returns a useful error; role-based access is enforced; data survives restarts; frontend can call endpoints; no keys/passwords are committed.

### P2 — Analytics, anomaly detection, forecasts and AI (HEAVY)

**Learn first:** pandas DataFrame, NumPy, mean/std, basic time series, unit tests, scikit-learn basics, API function contracts.

**Function interface proposal:** Pure functions should accept clean data and return plain dicts/lists. For example, `detect_anomalies(readings, config) -> list[dict]`, `forecast_usage(daily_usage, days=30) -> dict`, `estimate_bill(usage, slabs) -> dict`. Agree exact keys with P1 and document them in `contracts.py`.

**Task order:**

1. Implement configurable threshold alerts. Test normal, spike and boundary readings.
2. Implement rolling z-score, using *past* observations only; handle fewer than N points and zero variance safely.
3. Implement night-hour usage rules with the campus timezone, and persistent water-flow checks for possible leaks. Label these **suspected** leaks, not confirmed leaks.
4. Build a baseline forecast (e.g. same weekday average); evaluate on held-out historical data before adding regression/Holt-Winters. Return a fallback when history is insufficient.
5. Implement slab-wise tariffs with configurable units, rates and fixed charges; no invented campus tariff rates.
6. Implement carbon estimate using a documented, configurable emissions factor and A–E grade thresholds; show assumptions.
7. Implement fair leaderboard: compare usage **per occupant** or relative to a baseline, not simply total usage of unequal-sized wings.
8. Optional advanced: Isolation Forest, tuned and evaluated separately; do not claim model accuracy without labeled data.
9. Optional AI: send only authorized, aggregated statistics to Gemini/Groq, never API keys or raw private readings; provide a deterministic summary fallback if the API is unavailable.

**Definition of done:** All analytics functions have deterministic unit tests, documented assumptions and graceful fallback behavior. P1 can import them without running a server or loading secrets.

### P3 — Frontend dashboard (Focused scope)

**Learn first:** HTML tags, CSS classes, basic JavaScript variables/functions, JSX, React components/props, `useState`, `useEffect`, basic `fetch`. You do NOT need to understand the database, JWT cryptography or machine learning.

**Task order:**

1. Learn how to run `npm install` and `npm run dev` in `frontend/`.
2. Create a simple sidebar, navbar and reusable `StatCard`.
3. Build `DashboardPage` with 4 cards: electricity, water, active alerts, meters.
4. Add a Chart.js line chart using sample JSON; then connect it to the API wrapper P1 provides.
5. Build `ReadingsPage` with a meter dropdown and reading-entry form; show success/error messages.
6. Build `BuildingsPage` and `AlertsPage` using simple lists/tables.
7. Build `LoginPage` UI and connect to P1's authentication provider; P1 handles token storage/security.
8. Add loading, empty and error states; make layouts usable on mobile.

**Definition of done:** Every page renders with mock data; forms validate required fields; UI never crashes on empty arrays; P1 can switch mock data to real API responses without rewriting components. Do not implement a second API client.

### P4 — Simulator, sample data, docs and sustainability UI (focused scope)

**Learn first:** Python loops, functions, lists, CSV files, `datetime`, basic JSON, running Python scripts, React props and simple tables.

**Task order:**

1. Write `sample_data/buildings.csv` and `sample_data/meters.csv` using fake campus identifiers.
2. Write `generate_readings.py` to generate at least 14–30 days of **interval usage** data. Use fixed random seed so demos are repeatable.
3. Generate normal usage plus explicitly labeled examples: electricity spike, overnight usage, constant water flow (possible leak). Avoid negative readings.
4. Write `simulator/README.md` with exact Windows commands and what each CSV column means.
5. After P1 publishes the API contract, write `send_readings.py` to POST one reading at a time; handle authentication, HTTP errors and a configurable delay. P1 supplies test credentials safely, not in committed files.
6. Build `CarbonScoreCard`, `LeaderboardTable`, `SavingsTargetCard` using props and sample JSON. P2 calculates values; P4 only displays them.
7. Maintain `docs/demo-script.md`: click-by-click demo from login to an alert to a chart.
8. Capture screenshots only from the running app; record known limitations honestly.

**Definition of done:** A teammate can regenerate the same sample CSV, send it to the backend, see the intended alert and follow the demo script. Components render from props without implementing business logic.

## 6. Roadmap and dependencies

This is a **suggested 6-week schedule**, not a deadline stated in the abstract. Adjust it to your event date.

| Phase | P1 | P2 | P3 | P4 | Team milestone |
|---|---|---|---|---|---|
| **Week 1: Foundations** | Repo, scaffold, API contract, DB plan | Define analytics inputs/outputs; sample tests | HTML/CSS/React basics; static layout | Python/CSV basics; sample datasets | Everyone can run project locally |
| **Week 2: First working slice** | DB + readings API + dashboard summary | Threshold alert rules | Cards + chart with mock JSON | CSV generator + documented scenarios | Enter a reading and see it in dashboard |
| **Week 3: MVP** | CSV import + auth + integration | Rolling z-score + leak/night rules | Reading form, alerts, building pages | POST simulator + demo docs | End-to-end MVP with alerts |
| **Week 4: Insights** | Analytics API routes | Baseline forecast, billing, carbon | Reports page and loading/error states | Carbon and leaderboard components | Forecast and bill demo |
| **Week 5: Advanced** | WebSockets + role checks + deployment prep | Optional Isolation Forest + AI summaries | Live dashboard UI | Live scenario demo + screenshots | Online demo candidate |
| **Week 6: Polish** | Tests, security, deployment | Model tests, assumptions | Mobile UI, bug fixes | Final README/demo script | Stable live demo + presentation |

### Minimum viable product (MVP): MUST ship

- Login (at least admin and resident views), seeded demo accounts.
- Buildings and meters with stored interval readings.
- Manual entry + CSV upload (simulator can post through same API).
- Daily/weekly/monthly electricity and water charts.
- Basic threshold alerts.
- Simple target and report view.
- Deployed frontend/backend with persistent database, if hosting is available.

### Stretch goals: implement only after MVP works

- Rolling z-score, nighttime and possible-leak detection, Isolation Forest.
- WebSocket live stream and next-month forecasts.
- Slab-wise tariff estimator and what-if savings slider.
- Carbon grades, normalized wing leaderboard.
- AI questions over aggregated, authorized statistics.

The abstract lists all of these as project features. If the event requires the complete scope, prioritize a working minimal version of each stretch feature before polishing visuals. Never present a mock feature as fully functional.

## 7. Setup on Windows 11

### Install once

- **Git for Windows** (Git Bash is optional; commands below use PowerShell).
- **VS Code** with Python and ESLint extensions.
- **Python 3.11+** and **Node.js LTS**; verify with `py --version`, `node --version`, `npm --version`.
- **Docker Desktop** for PostgreSQL, or a locally installed PostgreSQL server.
- **GitHub account**. GitHub CLI (`gh`) is optional, not a built-in Windows command.

### P1: Create repository (PowerShell)

```powershell
mkdir sparkwatch
cd sparkwatch
git init -b main
# Add README.md, .gitignore and the initial project files
git add .
git commit -m "chore: initialize SparkWatch repository"
```

Create an empty GitHub repository named `sparkwatch` in the GitHub website (do not initialize it with a README if your local repo already has one). Copy its actual URL, then:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/sparkwatch.git
git push -u origin main
```

Replace `YOUR_USERNAME` with the real owner. GitHub may ask you to authenticate in a browser; password-based Git HTTPS authentication is not supported.

### Everyone else: Clone and work in their own branch

```powershell
git clone https://github.com/YOUR_USERNAME/sparkwatch.git
cd sparkwatch
git switch -c feat/frontend-dashboard  # P3 example; choose YOUR branch
```

Branch names: `feat/backend-core`, `feat/analytics`, `feat/frontend-dashboard`, `feat/simulator-docs`. P1 may work on a backend feature branch as well. **Never all push directly to `main`.**

### Run backend (PowerShell)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

If PowerShell blocks activation, use `\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `\.venv\Scripts\python.exe -m uvicorn app.main:app --reload` without activating. Run commands after P1 has committed the corresponding files and configured the database. Open `http://127.0.0.1:8000/docs` for interactive API documentation.

### Run frontend (a second PowerShell terminal)

```powershell
cd frontend
npm install
npm run dev
```

Vite prints the local URL, usually `http://localhost:5173`. P1 must configure CORS for the local frontend origin and `VITE_API_BASE_URL` for the frontend. Restart Vite after changing `.env` values.

### Database

P1 supplies `docker-compose.yml` and `.env.example`; copy the example to `.env`, set local credentials, then run from repository root:

```powershell
docker compose up -d db
```

`db` must match the actual service name in the compose file. P1 runs migrations before seeding data. Never commit `.env`, `.venv/`, `node_modules/`, tokens or database dumps containing private data.

## 8. Git/GitHub collaboration — exact daily routine

### Before starting work

```powershell
git switch main
git pull origin main
git switch feat/frontend-dashboard
git merge main
```

If the feature branch does not exist yet, use `git switch -c feat/frontend-dashboard` after updating `main`. Do not use the P3 branch name unless you are P3.

### After finishing a small feature

```powershell
git status
git add frontend/src/pages/DashboardPage.jsx frontend/src/components/dashboard/
git commit -m "feat(frontend): add dashboard cards and usage chart"
git push -u origin feat/frontend-dashboard
```

Change the paths and branch name to your own. Open GitHub, select **Compare & pull request**, explain what changed, add screenshots or test results, request review from P1, and merge only after checks pass. Pull requests let teammates review changes before they enter `main`.

### Rules

1. One issue/task per pull request when practical.
2. Do not edit someone else's owned files without asking.
3. Do not commit secrets or generated folders.
4. Run relevant tests before requesting review.
5. Resolve merge conflicts with the file owner; do not blindly overwrite their code.
6. Make small, descriptive commits (`feat`, `fix`, `docs`, `test`).
7. Agree on the API contract before connecting frontend and backend.

## 9. Integration protocol and testing

### P1 gives P3/P4 these items early

- A running backend URL and `/docs` endpoint.
- Sample JSON responses and exact endpoint paths.
- Demo meter IDs and role permissions.
- Error response shape, authentication method and CORS setup.
- A stable mock mode so P3/P4 can work offline.

### P2 gives P1

- Function names, arguments, return structures and exceptions.
- Unit tests with deterministic sample readings.
- Required configuration for thresholds, billing and carbon assumptions.

### Acceptance tests (run before demo)

- Add a reading through the form → it appears in history and summary.
- Upload a valid CSV → accepted count and chart totals are correct.
- Upload invalid CSV → clear validation errors; no silent corruption.
- Send simulated spike → expected alert is created.
- Simulate constant water usage → suspected-leak rule fires only when conditions are met.
- Resident A cannot access Resident B's private unit readings.
- Daily totals = sum of interval readings for that day and meter type.
- Missing forecast history returns a graceful fallback.
- Browser refresh and backend restart do not erase persisted data.
- App behaves sensibly when API or LLM provider is unavailable.

### Minimum test commands (once P1 sets them up)

```powershell
# backend terminal, with venv activated
python -m pytest

# frontend terminal
npm run build
```

## 10. Security, data correctness and deployment

- **Use fake demo data** unless campus authorities authorize actual readings and access.
- Keep API keys, database passwords and JWT signing secrets in environment variables.
- JWT validation and role permissions must happen on backend endpoints and WebSockets, not only in React.
- Passwords must be securely hashed; do not log passwords or bearer tokens.
- Validate file size, type, header columns, date format, meter ownership and numeric ranges on CSV upload.
- Use HTTPS/WSS for hosted deployment; restrict CORS to approved origins.
- For production, use a persistent managed PostgreSQL instance and a hosting plan that supports your WebSocket needs. Free-tier availability and sleeping policies may change.
- Anomaly alerts are heuristic; forecast accuracy depends on history. Show data coverage and limitations.
- Carbon conversion factors, tariffs and A–E grades are **configurable assumptions**, not universal official campus values.
- Never send raw personal meter histories or credentials to an external LLM; aggregate and authorize first.
- Provide a backup demo path: preloaded data + screenshots/video in case internet or hosting fails.

## 11. What to do in the first 48 hours

**First team meeting (45–60 min):** Confirm roles, pick a 6-week or event-specific deadline, agree that interval readings are the canonical format, decide what counts as a wing, and freeze the first API endpoints.

**P1:** Create GitHub repo, invite collaborators, add README, scaffolds, `docs/api-contract.md`, `.env.example`, and `/health` endpoint. Share first pull request.

**P2:** Write `backend/analytics/anomaly_rules.py` with a simple threshold rule and tests; propose forecast/billing interfaces.

**P3:** Make a static dashboard with sidebar, 4 stat cards and one chart using mock data.

**P4:** Generate 14 days of CSV data for two buildings with at least one spike and one possible leak; document exactly how to reproduce it.

**48-hour check:** Each person shows a running local result and a pushed branch/PR. No one should be blocked waiting for the entire backend.

## 12. Project terminology glossary

| Term | Meaning |
|---|---|
| Repository (repo) | Shared folder of project code and its Git history |
| Commit | Saved checkpoint in Git |
| Branch | Separate line of work so features do not interfere |
| Pull request (PR) | Request to review and merge your branch into `main` |
| API | Rules for frontend/scripts to ask backend for data |
| Endpoint | Specific API address such as `/api/v1/readings` |
| JSON | Common structured text format for API requests/responses |
| CSV | Spreadsheet-like plain text file, one row per record |
| Database | Persistent structured storage |
| JWT | Signed token identifying a logged-in user |
| React component | Reusable UI function, e.g. `StatCard` |
| Props | Inputs passed to a React component |
| WebSocket | Long-lived connection for server-pushed updates |
| Anomaly | Unusual reading that may warrant investigation |
| Forecast | Estimated future consumption, not guaranteed usage |
| Docker | Tool for running services in reproducible containers |
| `.env` | Local secret/configuration file; keep out of Git |

## 13. Open decisions to settle as a team

- **Exact deadline and judging criteria:** Not provided in the abstract. Reorder the roadmap once known.
- **Real data:** Is there approved campus data, or will the demo be entirely simulated?
- **Meter resolution:** Hourly is best for nighttime/leak demonstrations; daily totals alone cannot show hourly behavior.
- **Campus timezone:** Use UTC in storage, convert to `Asia/Kolkata` for night rules and display.
- **Bill tariff:** Need verified tariff slabs; until then use clearly labeled illustrative configuration.
- **Carbon grade:** Agree and document grade thresholds and emission factor; do not imply official certification.
- **User permissions:** Decide whether managers are assigned one or multiple buildings.
- **Deployment:** Choose hosting only after checking current pricing, persistence and WebSocket support.
- **AI:** Decide if the app must function without an external AI key (recommended: yes).

## 14. Final demo sequence (5–7 minutes)

1. Explain the campus electricity/water monitoring problem (20–30 sec).
2. Log in as admin; show buildings, meters and dashboard (45 sec).
3. Enter a reading or upload CSV; chart updates (60 sec).
4. Run simulator with a spike or suspected leak; show alert (60 sec).
5. Show forecast, bill estimate and assumptions (60 sec).
6. Show carbon score/leaderboard and savings target (45 sec).
7. If implemented, demonstrate WebSocket live updates and AI question answering (45 sec).
8. Explain architecture, team contributions, limitations and future improvements (30 sec).

**Success criterion:** A real end-to-end data flow works: **generated or entered reading → validated backend → database → analytics → visible dashboard/alert**. That is more valuable than many disconnected mock screens.
