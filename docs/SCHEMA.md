# SparkWatch: Shared Database Schema (P1)

Models live in `backend/app/models.py`. Run `python create_tables.py` then `python seed.py` from `backend/`.

## Tables
| Table | Key fields |
|---|---|
| users | id, name, email (unique), password_hash, role, unit_id (nullable) |
| buildings | id, name |
| floors | id, building_id, label |
| units | id, floor_id, name, wing |
| meters | id, unit_id, meter_type, label, active |
| readings | id, meter_id, timestamp_utc, value, source |
| alerts | id, meter_id, reading_id (nullable), rule, severity, message, created_at, status |
| targets | id, building_id, meter_type, period_start, period_end, target_usage |
| manager_buildings | user_id, building_id (extra table: which buildings a manager can see) |

## Hierarchy
building > floor > unit > meter > readings (and alerts)

## Conventions (everyone must follow)
- `readings.value` is **usage during the interval**, NOT a cumulative meter counter.
- Units: electricity in **kWh**, water in **litres**. Never mix them.
- All timestamps are **UTC**.
- `value` must be >= 0 (database check).
- One reading per meter per timestamp (unique `meter_id + timestamp_utc`), so a CSV re-upload cannot create duplicates.
- Cumulative counters, if ever imported, must be converted to non-negative interval differences first (handle resets/rollovers).

## Allowed values
- `users.role`: resident, manager, admin
- `meters.meter_type` / `targets.meter_type`: electricity, water
- `readings.source`: manual, csv, simulator
- `alerts.rule`: spike, night_usage, leak, threshold, ml_anomaly
- `alerts.severity`: low, medium, high
- `alerts.status`: new, acknowledged, resolved

## Access rules
- Resident: sees only their assigned unit (`users.unit_id`).
- Manager: sees only buildings listed in `manager_buildings`.
- Admin: sees and manages everything.

## Auth notes
- Passwords are hashed with passlib `pbkdf2_sha256`. The login module must use the same CryptContext to verify them.
- Tokens (JWT) must be validated on the server.
- Never commit `.env`. Seed passwords come from `SEED_*_PASSWORD` variables.

## Local setup
1. Create `backend/.env` with `DATABASE_URL=sqlite:///./sparkwatch.db` (local) or the PostgreSQL URL (deployed), plus the three `SEED_*_PASSWORD` variables.
2. `python create_tables.py`
3. `python seed.py` (creates admin@demo.com, manager@demo.com, resident@demo.com, one building, 2 units, 4 meters, 7 days of hourly readings, 2 targets).