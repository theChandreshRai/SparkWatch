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
| PATCH | `/api/v1/meters/{meter_id}/assignment` | Admin or manager assigns/unassigns a resident |
| GET / POST | `/api/v1/readings` | Filter history or enter one reading |
| POST | `/api/v1/readings/upload` | Import a CSV file |
| GET | `/api/v1/alerts` | List detected alerts within the caller's scope |
| GET | `/api/v1/dashboard/summary` | Electricity, water, meter, alert totals |
| GET | `/api/v1/dashboard/timeseries` | UTC day, week, or month chart points |
| GET | `/api/v1/insights/forecast` | Forecast one permitted meter's daily usage |

### Example: login

`POST /api/v1/auth/login`

```json
{"email":"admin@example.local","password":"your local password"}
```

Response: `{"access_token":"...","token_type":"bearer"}`. Do not put a token in source control.

### Example: hierarchy

Create a building with `{"name":"Demo Hostel"}`. Use its returned `id` to create a floor with `{"building_id":1,"label":"Ground"}`. Use that floor's ID to create a unit with `{"floor_id":1,"name":"Room 101","wing":"A"}`. Use the unit's ID to create a meter with `{"unit_id":1,"meter_type":"electricity","label":"Room 101 electricity"}`. IDs shown here are examples; use the IDs returned by your own database.

To assign a meter to a resident in the same unit, send `{"user_id": 2}` to `PATCH /api/v1/meters/1/assignment`. Send `{"user_id": null}` to remove the assignment. A meter can be assigned to one resident at a time; a resident can have multiple meters. Managers can only change meters in their assigned building. Existing unassigned meters continue to be shared with residents of their unit.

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

Each new manual, CSV, or simulator reading runs the anomaly rules. A detected anomaly and its reading are stored together; duplicate readings do not create duplicate alerts. `GET /api/v1/alerts` returns newest alerts first and accepts `status=new|acknowledged|resolved` and `limit` (1–100). Its scope matches the caller's buildings, unit, and assigned meters. New alerts have `status=new`; changing that status is not available yet.

For the demo, electricity above **12 kWh per interval** triggers `threshold_exceeded`, which includes the simulator's 15 kWh spike. This is a demonstration setting, not a calibrated campus threshold. P2's rolling Z-score, nighttime usage, and persistent water-flow rules also run with their current defaults. The simulator's 8-litre leak scenario is below the current persistent-flow threshold of 20 litres, so it does not trigger that rule as written. Alerts are generated for newly accepted readings; existing readings are not backfilled.

### Dashboard

`GET /api/v1/dashboard/summary` accepts optional `building_id`, `from`, and `to`. It returns `electricity_kwh`, `water_litres`, `meter_count`, and `active_alerts`. The alert count includes all visible alerts with `status=new`; it is not limited by the reading date filters.

`GET /api/v1/dashboard/timeseries` requires `meter_type=electricity` or `meter_type=water`. It also accepts optional `building_id`, `interval=hour|day|week|month`, `from`, and `to`. Each point has `timestamp` and `usage`. Buckets use Asia/Kolkata calendar boundaries, then return their timestamps in UTC. The frontend requests hourly buckets for the last 24 hours and daily buckets for its 7- and 30-day views.

### Forecast

`GET /api/v1/insights/forecast?meter_id=1&horizon_days=7` uses the caller's normal meter permissions. `horizon_days` defaults to 7 and accepts 1–30. The backend adds stored interval readings into daily totals using Asia/Kolkata dates, then calls P2's weekday-average forecast. The response names the meter, unit (`kWh` or `litres`), first and last history dates, number of history days, method, and dated predictions. The prediction dates start after the **last recorded day**, which may be in the past if readings are old. When too few matching weekdays are available, the method uses the overall average. A meter without readings returns `422`.

This is a simple estimate from demo or manually entered data, not a guarantee of future consumption. The website has no forecast screen yet.

## Current limits

The API does not yet calculate bills, carbon scores, or savings targets. A local development database should not be exposed on the internet as a production service.

The frontend login, inventory, readings, alerts, dashboard totals, and usage chart use the real API. The website requests the 100 newest alerts for its Alerts page and the 3 newest for the dashboard; the dashboard count includes every visible new alert. The simulator's sample CSV uses labels such as `M001` and a `scenario` column, while this upload endpoint requires a numeric database meter ID and a `source` column. `simulator/send_readings.py` maps the labels, sets `source=simulator`, and uploads the converted rows through this API. The original CSV files are not directly interchangeable with the upload format.
