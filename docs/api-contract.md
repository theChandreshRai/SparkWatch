# SparkWatch API contract (current backend)

Base URL for local development: `http://127.0.0.1:8000`. Interactive documentation: `/docs`. The routes below are implementation choices for this project, not endpoints specified by the abstract.

## Shared rules

- Every `/api/v1` route except login needs `Authorization: Bearer <access_token>`.
- Login returns a 30-minute JWT. Send email and password as JSON. The server checks the signed token on every protected request.
- `401` means missing or invalid login, `403` means the role or assigned scope lacks access, `404` means a requested item does not exist, `409` means a duplicate conflicts with a database constraint, and `422` means invalid input.
- A resident sees only their assigned unit. An unassigned meter is shared with residents of its unit; a meter assigned to one resident and its readings are visible only to that resident. A manager sees one assigned building. An admin sees all buildings. Only admins can create buildings, floors, units, and meters. Admins can create any account; managers can create resident accounts only in their assigned building. Managers and admins may assign meters within their scope to residents in the same unit. Residents and managers may enter readings within their scope; CSV upload is for managers and admins.
- Readings are **usage during an interval**, never cumulative counter values. Electricity uses kWh; water uses litres. Timestamps must include a timezone, and responses are normalized to UTC. Duplicate `meter_id` + timestamp pairs are rejected.
- All data currently comes from manually entered or simulated readings. Do not present it as real campus measurements.

## Routes

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Public process check |
| POST | `/api/v1/auth/login` | Get a bearer token |
| GET | `/api/v1/auth/me` | Current account and role |
| GET | `/api/v1/users` | Admin lists all accounts; manager lists residents in their building |
| POST | `/api/v1/users` | Admin creates any role; manager creates residents in their building |
| GET / POST | `/api/v1/buildings` | List or create buildings |
| GET | `/api/v1/buildings/{building_id}` | Get one building |
| GET / POST | `/api/v1/floors` | List or create floors |
| GET / POST | `/api/v1/units` | List or create units |
| GET / POST | `/api/v1/meters` | List or create meters |
| GET | `/api/v1/reports/readings.csv` | Download scoped readings for an IST date range |
| GET | `/api/v1/reports/summary.pdf` | Download a scoped daily usage summary as a PDF |
| PATCH | `/api/v1/meters/{meter_id}/assignment` | Admin or manager assigns/unassigns a resident |
| GET / POST | `/api/v1/readings` | Filter history or enter one reading |
| POST | `/api/v1/readings/upload` | Import a CSV file |
| GET | `/api/v1/alerts` | List detected alerts within the caller's scope |
| PATCH | `/api/v1/alerts/{alert_id}/status` | Admin or manager acknowledges or resolves an alert in their building |
| GET | `/api/v1/dashboard/summary` | Electricity, water, meter, alert totals |
| GET | `/api/v1/dashboard/daily-average` | Mean daily electricity and water usage over the previous 14 complete IST days |
| GET | `/api/v1/dashboard/timeseries` | UTC day, week, or month chart points |
| GET | `/api/v1/insights/forecast` | Forecast one permitted meter's daily usage |
| POST | `/api/v1/insights/bill-estimate` | Estimate a bill using supplied tariff slabs |
| GET | `/api/v1/insights/rules` | Explain usage changes and active alerts |
| POST | `/api/v1/insights/recommendations` | Generate scoped, on-demand recommendations with Gemini or rule fallback |
| GET | `/api/v1/sustainability/carbon` | Estimate emissions for visible readings |
| GET | `/api/v1/sustainability/leaderboard` | Rank wings in a permitted building |
| GET / POST | `/api/v1/targets` | List or create building savings targets |

### Example: login

`POST /api/v1/auth/login`

```json
{"email":"admin@example.local","password":"your local password"}
```

Response: `{"access_token":"...","token_type":"bearer"}`. Do not put a token in source control.

### Example: hierarchy

Create a building with `{"name":"Demo Hostel"}`. Use its returned `id` to create a floor with `{"building_id":1,"label":"Ground"}`. Use that floor's ID to create a unit with `{"floor_id":1,"name":"Room 101","wing":"A"}`. Use the unit's ID to create a meter with `{"unit_id":1,"meter_type":"electricity","label":"Room 101 electricity"}`. IDs shown here are examples; use the IDs returned by your own database.

To assign a meter to a resident in the same unit, send `{"user_id": 2}` to `PATCH /api/v1/meters/1/assignment`. Send `{"user_id": null}` to remove the assignment. A meter can be assigned to one resident at a time; a resident can have multiple meters. Managers can only change meters in their assigned building. Existing unassigned meters continue to be shared with residents of their unit.

`GET /api/v1/meters` also returns `last_reading_utc` and `reporting_status`. A meter is `recent` when its latest non-future reading is within two hours, `stale` when older, `no_data` when it has no readings, or `inactive` when disabled. This is a freshness indicator, not a physical connection test. The dashboard's **Meters Reporting** count uses `recent` meters.

### Example: reading

`POST /api/v1/readings`

```json
{
  "meter_id": 1,
  "timestamp_utc": "2026-12-02T06:30:00Z",
  "value": 4.2,
  "source": "manual"
}
```

Valid `source` values: `manual`, `csv`, `simulator`. A reading is stored only for a known active meter within the caller's scope. The response includes its database `id` and UTC timestamp.

`GET /api/v1/readings` accepts `meter_id`, `from`, `to`, `limit`, and `order=asc|desc` query parameters. The `from` and `to` values must include timezones. Results are ordered oldest first by default; use `order=desc` for recent readings. The limit is at most 1000 per request.

### CSV upload

`POST /api/v1/readings/upload` accepts a multipart form file with this header and UTF-8 text:

```csv
meter_id,timestamp_utc,value,source
1,2026-12-02T06:30:00Z,4.2,csv
```

The response has `accepted`, `rejected`, and `errors` with line numbers. Each row uses the same ingestion function as manual entry. The maximum file size is 2 MB. Valid rows are saved even if other rows in the file are rejected.

### Alerts

Each new manual, CSV, or simulator reading runs the anomaly rules. A detected anomaly and its reading are stored together; duplicate readings do not create duplicate alerts. `GET /api/v1/alerts` returns alerts ordered by the reading's occurrence time and accepts `status=new|acknowledged|resolved` and `limit` (1–100). Its scope matches the caller's buildings, unit, and assigned meters. Each result includes `reading_timestamp_utc` (when the measurement happened) and `created_at` (when the alert was saved). Bulk imports can give many alerts the same `created_at`; the website displays the reading time. New alerts start with `status=new`. Staff can send `{"status":"acknowledged"}` to `PATCH /api/v1/alerts/{alert_id}/status`, then `{"status":"resolved"}`. The transitions must occur in that order; residents cannot change alert status, and managers can change only alerts in their assigned building.

For the demo, electricity above **12 kWh per interval** triggers `threshold_exceeded`, which includes the simulator's 15 kWh spike. This is a demonstration setting, not a calibrated campus threshold. P2's rolling Z-score, nighttime usage, and persistent water-flow rules also run. Stored rolling Z-score alerts require at least 12 earlier readings and flag upward changes only; downward changes remain available in P2's analytics function but are not stored as consumption alerts. A new rolling alert is medium severity for a Z-score from 3 up to 5 and high severity for 5 or more. Other demo rules remain high severity. Existing alert severity is not retroactively changed. The simulator's ten 25-litre readings exceed the persistent-flow threshold of 20 litres and trigger a possible-leak alert. Alerts are generated for newly accepted readings; existing readings are not backfilled.

The website's bell in the top-left header lists recent new and acknowledged alerts. Multiple rules attached to one reading appear as one notification. It refreshes every minute and when opened. The full alert list and acknowledge/resolve actions remain on **Alerts**. No email service is required.

### Dashboard

`GET /api/v1/dashboard/summary` accepts optional `building_id`, `from`, and `to`. It returns `electricity_kwh`, `water_litres`, `meter_count`, and `active_alerts`. The alert count includes all visible alerts with `status=new` or `status=acknowledged`; it is not limited by the reading date filters.

`GET /api/v1/dashboard/daily-average` uses the 14 complete Asia/Kolkata calendar days before today. It sums interval readings in the caller's scope and divides each resource total by 14, including days with no readings as zero usage. Admins see all buildings, managers their assigned building, and residents permitted meters in their unit. The response includes `electricity_readings` and `water_readings` so the website can distinguish an actual zero average from no data; it shows "no readings" if a resource has none in the window. The endpoint returns the inclusive `period_start` and exclusive `period_end_exclusive` boundaries.

`GET /api/v1/dashboard/timeseries` requires `meter_type=electricity` or `meter_type=water`. It also accepts optional `building_id`, `interval=hour|day|week|month`, `from`, and `to`. Each point has `timestamp` and `usage`. Buckets use Asia/Kolkata calendar boundaries, then return their timestamps in UTC. The frontend requests hourly buckets for the last 24 hours and daily buckets for its 7- and 30-day views.

### Report export

`GET /api/v1/reports/readings.csv?from_date=2026-12-01&to_date=2026-12-30` downloads stored interval readings for inclusive IST calendar dates. The range may cover at most 90 days. Optional `building_id` and `meter_type=electricity|water` filters use normal role permissions. The CSV includes reading time in IST, building, unit, wing, meter, value, unit of measure, and source. User-supplied names are escaped to prevent spreadsheet formula execution. `GET /api/v1/reports/summary.pdf` uses the same date and role scope rules and returns a downloadable PDF with totals and a daily breakdown; it also accepts optional `building_id`. On **Insights & Reports**, use **Download CSV** for individual readings or **Download PDF** for the daily summary.

### Forecast

`GET /api/v1/insights/forecast?meter_id=1&horizon_days=7` uses the caller's normal meter permissions. `horizon_days` defaults to 7 and accepts 1–30. The backend adds stored interval readings into daily totals using Asia/Kolkata dates, then calls P2's weekday-average forecast. The response names the meter, unit (`kWh` or `litres`), first and last history dates, number of history days, method, and dated predictions. The prediction dates start after the **last recorded day**, which may be in the past if readings are old. When too few matching weekdays are available, the method uses the overall average. A meter without readings returns `422`.

This is a simple estimate from demo or manually entered data, not a guarantee of future consumption. The website shows it on **Insights & Reports** after a meter is selected.

### Bill estimate

`POST /api/v1/insights/bill-estimate` requires login and a tariff supplied by the caller. Example body:

```json
{"meter_type":"electricity","usage":120,"slabs":[{"up_to":100,"rate":5},{"up_to":null,"rate":7}],"fixed_charge":10}
```

The response gives a per-slab breakdown and `total_bill` in INR. For this example the total is ₹650. `up_to` values are cumulative limits; the final slab must have `up_to: null`. This calculation does not read a meter or use an official tariff. Supply the period's usage and verified rates yourself before interpreting it as a real bill.

### Carbon and wing comparison

`GET /api/v1/sustainability/carbon` sums readings visible to the caller. It accepts optional `building_id`, `from`, and `to` filters, with timezone-aware dates. It returns the reading count, electricity and water totals, estimated kg CO2e, a grade, and every factor used. The current factors are **illustrative only**: 0.7 kg CO2e/kWh and 0.001 kg CO2e/litre. Grade limits are A ≤10, B ≤25, C ≤50, D ≤100, and E above 100 kg CO2e for the selected period. A result with `reading_count: 0` means there is no measurement basis; do not treat its grade as a real assessment.

`GET /api/v1/sustainability/leaderboard?building_id=1` is for admins and managers. It accepts optional `from` and `to`. It ranks wings in that building by combined electricity and water usage **per resident**, using P2's leaderboard function. A wing must have at least one resident and readings for both resource types to enter the ranking. `excluded_wings` counts wings lacking that data. With no date filter the comparison uses all stored readings, so comparisons are meaningful only when the wings have comparable coverage.

### Rule-based insights

`GET /api/v1/insights/rules?period_days=7` compares visible electricity and water usage from the latest 7 days against the previous 7 days. `period_days` accepts 1–90; optional `building_id` uses normal scope checks. It also reports the count of visible new alerts. The `insights` list comes from P2's deterministic rule-based text function; it does not call an LLM. Old demo readings outside those windows will not appear in the usage comparison.

### On-demand AI recommendations

`POST /api/v1/insights/recommendations` requires a bearer token. Example body: `{"period_days":7}`. `period_days` accepts 1–30 and defaults to 7. An admin can optionally add `"building_id":1`; managers and residents cannot request another building. The backend compares the last N days with the previous N days, counts visible active alerts by rule, and sends **only aggregate numbers and rule counts** to Gemini. It does not send names, credentials, meter IDs, or individual readings. Results include the same factual summary, reading counts, source (`gemini` or `rules`), and up to three suggestions. The alert count includes all visible active alerts, regardless of the usage date window.

Set `GEMINI_API_KEY` in the untracked `backend/.env` to enable Gemini. The default model is `gemini-3.5-flash-lite`; `GEMINI_MODEL` can override it. No call is made until a user clicks **Generate recommendations** or sends the POST request. If there is no data, no key, or Gemini is unavailable, the endpoint returns a clearly labeled rule-based response. The LLM explains calculated facts; it does not detect anomalies or diagnose faults. The free tier may use prompts to improve Google products, so use demo or authorized data only. The project does not enable billing.

### Savings targets

Admins and managers may create and view targets at `/api/v1/targets`; managers are limited to their building. Residents cannot use this route. A target specifies `building_id`, `meter_type`, `period_start`, `period_end`, and positive `target_usage`. Dates are IST calendar dates. Example:

```json
{"building_id":1,"meter_type":"electricity","period_start":"2026-12-01","period_end":"2026-12-14","target_usage":500}
```

The response includes actual usage from stored readings up to now, reading count, percentage of target used, and status (`no_data`, `in_progress`, `met`, or `exceeded`). Progress over 100% means the target was exceeded. An exact duplicate building, resource, and date range returns `409`. The website form is on **Insights & Reports**.

## Current limits

The API does not stream live WebSocket updates. A local development database should not be exposed on the internet as a production service.

The frontend login, inventory, readings, alerts, insights and reports, dashboard totals, and usage chart use the real API. The website requests the 100 newest alerts for its Alerts page and the 3 newest for the dashboard; the dashboard count includes every visible new or acknowledged alert. The simulator's sample CSV uses labels such as `M001` and a `scenario` column, while this upload endpoint requires a numeric database meter ID and a `source` column. `simulator/send_readings.py` maps the labels, sets `source=simulator`, and uploads the converted rows through this API. The original CSV files are not directly interchangeable with the upload format.
