"""Scoped, date-filtered reading export for reports."""

import csv
import io
from datetime import date, datetime, time, timedelta, timezone
from collections import defaultdict
from html import escape
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Building, Floor, Meter, Unit, User
from app.routes.dashboard import scoped_readings
from app.security import current_user, resolve_scope

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])
IST = ZoneInfo("Asia/Kolkata")
HEADERS = (
    "timestamp_ist", "building", "floor", "unit", "wing", "meter_id",
    "meter_label", "meter_type", "value", "unit_of_measure", "source",
)


def safe_text(value: str | None) -> str:
    """Prevent spreadsheet formulas in names supplied by users."""
    text = value or ""
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def report_readings(session, user, from_date, to_date, building_id, meter_type=None):
    """Apply the same date and permission filters to every report format."""
    if to_date < from_date or (to_date - from_date).days >= 90:
        raise HTTPException(status_code=422, detail="Choose an ordered date range of at most 90 days")
    building_id, unit_id = resolve_scope(session, user, building_id)
    start = datetime.combine(from_date, time.min, IST)
    end = datetime.combine(to_date + timedelta(days=1), time.min, IST)
    resident_id = user.id if user.role == "resident" else None
    readings = scoped_readings(
        session, building_id, start, end - timedelta(microseconds=1),
        meter_type=meter_type, unit_id=unit_id, resident_id=resident_id,
    )
    return readings, building_id


def render_summary_pdf(from_date, to_date, scope, readings):
    """Build a downloadable usage summary with one row per local calendar day."""
    daily = defaultdict(lambda: {"electricity": 0.0, "water": 0.0})
    meter_ids = set()
    for reading, resource in readings:
        timestamp = reading.timestamp_utc
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        daily[timestamp.astimezone(IST).date()][resource] += float(reading.value)
        meter_ids.add(reading.meter_id)

    output = io.BytesIO()
    document = SimpleDocTemplate(output, pagesize=(8.27 * inch, 11.69 * inch),
                                 leftMargin=48, rightMargin=48, topMargin=48, bottomMargin=48)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("SparkWatch usage report", styles["Title"]),
        Spacer(1, 12),
        Paragraph(f"<b>Scope:</b> {escape(scope)}", styles["Normal"]),
        Paragraph(f"<b>Dates:</b> {from_date} to {to_date} (IST)", styles["Normal"]),
        Paragraph(f"<b>Generated:</b> {datetime.now(IST):%Y-%m-%d %H:%M} IST", styles["Normal"]),
        Spacer(1, 16),
    ]
    totals = [
        ["Electricity", f"{sum(day['electricity'] for day in daily.values()):,.2f} kWh"],
        ["Water", f"{sum(day['water'] for day in daily.values()):,.2f} litres"],
        ["Readings", str(len(readings))],
        ["Meters", str(len(meter_ids))],
    ]
    summary = Table(totals, colWidths=[2.3 * inch, 3.8 * inch], hAlign="LEFT")
    summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0f7f4")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#bdd3ca")),
    ]))
    story.extend([summary, Spacer(1, 20), Paragraph("Daily usage", styles["Heading2"])])
    rows = [["Date (IST)", "Electricity (kWh)", "Water (litres)"]]
    rows.extend([day.isoformat(), f"{values['electricity']:,.2f}", f"{values['water']:,.2f}"]
                for day, values in sorted(daily.items()))
    if len(rows) == 1:
        story.append(Paragraph("No readings in the selected date range.", styles["Normal"]))
    else:
        table = Table(rows, colWidths=[2 * inch, 2 * inch, 2.1 * inch], repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2e7d6d")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f7f6")]),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(table)
    story.extend([Spacer(1, 14), Paragraph(
        "Totals use stored interval readings. This usage report is not a bill. "
        "Download CSV for individual readings.", styles["Normal"]),
    ])
    document.build(story)
    return output.getvalue()


@router.get("/readings.csv", response_class=Response)
def export_readings_csv(
    from_date: date,
    to_date: date,
    building_id: int | None = Query(default=None, gt=0),
    meter_type: Literal["electricity", "water"] | None = None,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    readings, _ = report_readings(session, user, from_date, to_date, building_id, meter_type)
    meter_ids = {reading.meter_id for reading, _ in readings}
    details = {}
    if meter_ids:
        details = {
            meter_id: (building, floor, unit, wing, label)
            for meter_id, building, floor, unit, wing, label in session.execute(
                select(Meter.id, Building.name, Floor.label, Unit.name, Unit.wing, Meter.label)
                .join(Unit, Meter.unit_id == Unit.id)
                .join(Floor, Unit.floor_id == Floor.id)
                .join(Building, Floor.building_id == Building.id)
                .where(Meter.id.in_(meter_ids))
            )
        }
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(HEADERS)
    for reading, resource in sorted(readings, key=lambda row: (row[0].timestamp_utc, row[0].id)):
        timestamp = reading.timestamp_utc
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        building, floor, unit, wing, label = details[reading.meter_id]
        writer.writerow((
            timestamp.astimezone(IST).isoformat(),
            safe_text(building), safe_text(floor), safe_text(unit), safe_text(wing),
            reading.meter_id, safe_text(label), resource, reading.value,
            "kWh" if resource == "electricity" else "litres", reading.source,
        ))
    filename = f"sparkwatch-readings-{from_date}-{to_date}.csv"
    return Response(
        content=output.getvalue(), media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/summary.pdf", response_class=Response)
def export_summary_pdf(
    from_date: date,
    to_date: date,
    building_id: int | None = Query(default=None, gt=0),
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
):
    readings, scoped_building_id = report_readings(session, user, from_date, to_date, building_id)
    if scoped_building_id is not None:
        building = session.get(Building, scoped_building_id)
        scope = building.name if building else "Selected building"
    else:
        scope = "Your visible meters" if user.role == "resident" else "All campus buildings"
    filename = f"sparkwatch-usage-{from_date}-{to_date}.pdf"
    return Response(
        content=render_summary_pdf(from_date, to_date, scope, readings),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
