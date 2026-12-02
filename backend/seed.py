import os
import random
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from passlib.context import CryptContext

from app.database import SessionLocal, Base, engine
from app.models import (User, Building, Floor, Unit, Meter, Reading,
                        Target, ManagerBuilding)

load_dotenv()

# pbkdf2_sha256 is pure Python, so it works even where bcrypt is blocked.
# The auth module must use this same CryptContext to verify passwords.
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def get_password(var):
    value = os.getenv(var)
    if not value:
        raise SystemExit(f"Set {var} in backend/.env before seeding.")
    return value


def electricity_kwh(hour):
    """Realistic hourly interval usage (kWh) for one hostel room."""
    base = 0.15 if hour < 6 else 0.5 if hour < 18 else 0.9 if hour < 23 else 0.4
    return round(max(0.0, random.gauss(base, 0.06)), 3)


def water_litres(hour):
    """Realistic hourly interval usage (litres) for one hostel room."""
    base = 3 if hour < 5 else 25 if hour < 9 else 8 if hour < 18 else 20 if hour < 22 else 5
    return round(max(0.0, random.gauss(base, 2)), 2)


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).first():
            print("Database already seeded. Delete sparkwatch.db to reseed.")
            return

        random.seed(42)

        # --- Buildings > floors > units > meters ---
        building = Building(name="Hostel A")
        db.add(building)
        db.flush()

        floor = Floor(building_id=building.id, label="Ground Floor")
        db.add(floor)
        db.flush()

        unit_101 = Unit(floor_id=floor.id, name="Room 101", wing="East")
        unit_102 = Unit(floor_id=floor.id, name="Room 102", wing="West")
        db.add_all([unit_101, unit_102])
        db.flush()

        meters = []
        for unit in (unit_101, unit_102):
            meters.append(Meter(unit_id=unit.id, meter_type="electricity",
                                label=f"{unit.name} Electricity"))
            meters.append(Meter(unit_id=unit.id, meter_type="water",
                                label=f"{unit.name} Water"))
        db.add_all(meters)
        db.flush()

        # --- Users (one per role) ---
        admin = User(name="Demo Admin", email="admin@demo.com",
                     password_hash=pwd_context.hash(get_password("SEED_ADMIN_PASSWORD")),
                     role="admin")
        manager = User(name="Demo Manager", email="manager@demo.com",
                       password_hash=pwd_context.hash(get_password("SEED_MANAGER_PASSWORD")),
                       role="manager")
        resident = User(name="Demo Resident", email="resident@demo.com",
                        password_hash=pwd_context.hash(get_password("SEED_RESIDENT_PASSWORD")),
                        role="resident", unit_id=unit_101.id)
        db.add_all([admin, manager, resident])
        db.flush()

        db.add(ManagerBuilding(user_id=manager.id, building_id=building.id))

        # --- 7 days of hourly interval readings (UTC) ---
        now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        start = now - timedelta(days=7)
        readings = []
        for meter in meters:
            for h in range(7 * 24):
                ts = start + timedelta(hours=h)
                if meter.meter_type == "electricity":
                    value = electricity_kwh(ts.hour)
                else:
                    value = water_litres(ts.hour)

                # Demo anomaly: Room 101 leaves its lights/heater on at night
                # during the most recent night. Useful for testing alerts.
                is_recent_night = (now - ts) < timedelta(hours=30) and 1 <= ts.hour <= 4
                if meter.unit_id == unit_101.id and meter.meter_type == "electricity" and is_recent_night:
                    value = round(random.uniform(1.6, 2.0), 3)

                readings.append(Reading(meter_id=meter.id, timestamp_utc=ts,
                                        value=value, source="simulator"))
        db.add_all(readings)

        # --- Saving targets for the current month ---
        month_start = now.replace(day=1, hour=0)
        month_end = month_start + timedelta(days=30)
        db.add_all([
            Target(building_id=building.id, meter_type="electricity",
                   period_start=month_start, period_end=month_end, target_usage=500.0),
            Target(building_id=building.id, meter_type="water",
                   period_start=month_start, period_end=month_end, target_usage=20000.0),
        ])

        db.commit()
        print(f"Seeded: 1 building, 2 units, {len(meters)} meters, "
              f"3 users, {len(readings)} readings, 2 targets.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()