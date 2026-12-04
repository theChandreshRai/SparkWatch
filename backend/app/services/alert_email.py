"""Optional SMTP email for recent high alerts, grouped once per API request."""

import logging
import os
import smtplib
import ssl
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from zoneinfo import ZoneInfo

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Building, Floor, Meter, Unit, User

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")


def queue_high_alert_emails(
    background_tasks: BackgroundTasks, session: Session, events: list[dict]
) -> None:
    """Prepare one digest per authorized staff member; never mail old imports."""
    if not os.environ.get("SMTP_HOST") or not os.environ.get("SMTP_FROM"):
        return
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    recent = [event for event in events if cutoff <= event["timestamp_utc"] <= datetime.now(timezone.utc)]
    if not recent:
        return
    meter_ids = {event["meter_id"] for event in recent}
    meters = {
        meter_id: (label, building_id, building_name)
        for meter_id, label, building_id, building_name in session.execute(
            select(Meter.id, Meter.label, Floor.building_id, Building.name)
            .join(Unit, Meter.unit_id == Unit.id)
            .join(Floor, Unit.floor_id == Floor.id)
            .join(Building, Floor.building_id == Building.id)
            .where(Meter.id.in_(meter_ids))
        )
    }
    by_recipient = defaultdict(list)
    staff = session.execute(
        select(User.email, User.role, User.building_id)
        .where(User.role.in_(("admin", "manager")))
    ).all()
    for event in recent:
        meter = meters.get(event["meter_id"])
        if meter is None:
            continue
        for email, role, assigned_building_id in staff:
            if role == "admin" or assigned_building_id == meter[1]:
                by_recipient[email].append((event, meter))
    for recipient, items in by_recipient.items():
        grouped = defaultdict(set)
        for event, (meter_label, _, building_name) in items:
            local_time = event["timestamp_utc"].astimezone(IST).strftime("%d %b %Y %I:%M %p IST")
            key = (building_name, meter_label, local_time, event["value"], event["meter_type"])
            grouped[key].add(event["rule"].replace("_", " "))
        lines = [
            "SparkWatch detected high-severity alerts from recent readings.",
            "Review and acknowledge them in the SparkWatch Alerts page.",
            "",
        ]
        for (building, meter, local_time, value, meter_type), rules in sorted(grouped.items()):
            unit = "kWh" if meter_type == "electricity" else "litres"
            lines.append(f"{building} / {meter} | {local_time} | {value:g} {unit}")
            lines.append("Rules: " + ", ".join(sorted(rules)))
            lines.append("")
        background_tasks.add_task(send_alert_email, recipient, "\n".join(lines))


def send_alert_email(recipient: str, body: str) -> None:
    """Send through STARTTLS; email failure must not undo stored readings."""
    message = EmailMessage()
    message["From"] = os.environ["SMTP_FROM"]
    message["To"] = recipient
    message["Subject"] = "SparkWatch: high usage alert digest"
    message.set_content(body)
    try:
        with smtplib.SMTP(
            os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587")), timeout=10
        ) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            username = os.environ.get("SMTP_USERNAME")
            password = os.environ.get("SMTP_PASSWORD")
            if username and password:
                smtp.login(username, password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("Could not send SparkWatch alert email")
