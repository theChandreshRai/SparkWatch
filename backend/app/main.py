"""HTTP entry point for the SparkWatch API."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import alerts, auth, buildings, dashboard, insights, meters, readings, reports, sustainability, targets

app = FastAPI(title="SparkWatch API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(buildings.router)
app.include_router(auth.router)
app.include_router(meters.router)
app.include_router(readings.router)
app.include_router(reports.router)
app.include_router(alerts.router)
app.include_router(dashboard.router)
app.include_router(insights.router)
app.include_router(sustainability.router)
app.include_router(targets.router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Confirm that the API process is responding."""
    return {"status": "ok"}
