"""Shapes of API requests and responses."""

from datetime import date, datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator


class NamedInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def name_is_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank")
        return value


class BuildingCreate(NamedInput):
    pass


class BuildingPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class FloorCreate(BaseModel):
    building_id: int = Field(gt=0)
    label: str = Field(min_length=1, max_length=50)

    @field_validator("label")
    @classmethod
    def label_is_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Label cannot be blank")
        return value


class FloorPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    building_id: int
    label: str


class UnitCreate(NamedInput):
    floor_id: int = Field(gt=0)
    wing: str | None = Field(default=None, max_length=100)


class UnitPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    floor_id: int
    name: str
    wing: str | None


class MeterCreate(BaseModel):
    unit_id: int = Field(gt=0)
    meter_type: Literal["electricity", "water"]
    label: str = Field(min_length=1, max_length=100)

    @field_validator("label")
    @classmethod
    def label_is_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Label cannot be blank")
        return value


class MeterPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    unit_id: int
    meter_type: Literal["electricity", "water"]
    label: str
    active: bool
    assigned_user_id: int | None
    last_reading_utc: datetime | None = None
    reporting_status: Literal["recent", "stale", "no_data", "inactive"] = "no_data"


class MeterAssignment(BaseModel):
    user_id: int | None = Field(default=None, gt=0)


class ReadingCreate(BaseModel):
    meter_id: int = Field(gt=0)
    timestamp_utc: AwareDatetime
    value: float = Field(ge=0, allow_inf_nan=False)
    source: Literal["manual", "csv", "simulator"]


class ReadingPublic(BaseModel):
    id: int
    meter_id: int
    timestamp_utc: datetime
    value: float
    source: Literal["manual", "csv", "simulator"]


class UploadResult(BaseModel):
    accepted: int
    rejected: int
    errors: list[dict[str, int | str]]


class AlertPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    meter_id: int
    reading_id: int | None
    rule: str
    severity: str
    message: str
    created_at: datetime
    reading_timestamp_utc: datetime | None
    status: Literal["new", "acknowledged", "resolved"]


class AlertStatusUpdate(BaseModel):
    status: Literal["acknowledged", "resolved"]


class DashboardSummary(BaseModel):
    electricity_kwh: float
    water_litres: float
    meter_count: int
    active_alerts: int


class DailyUsageAverage(BaseModel):
    days: int
    period_start: datetime
    period_end_exclusive: datetime
    electricity_kwh_per_day: float
    water_litres_per_day: float
    electricity_readings: int
    water_readings: int


class ForecastPoint(BaseModel):
    date: date
    usage: float
    method: str


class ForecastPublic(BaseModel):
    meter_id: int
    meter_type: Literal["electricity", "water"]
    unit: Literal["kWh", "litres"]
    history_start: date
    history_end: date
    history_days: int
    forecast_days: int
    method: str
    forecasts: list[ForecastPoint]


class TariffSlab(BaseModel):
    up_to: float | None = Field(ge=0)
    rate: float = Field(ge=0, allow_inf_nan=False)


class BillEstimateInput(BaseModel):
    meter_type: Literal["electricity", "water"]
    usage: float = Field(ge=0, allow_inf_nan=False)
    slabs: list[TariffSlab] = Field(min_length=1)
    fixed_charge: float = Field(default=0, ge=0, allow_inf_nan=False)


class BillBreakdown(BaseModel):
    units: float
    rate: float
    charge: float


class BillEstimatePublic(BaseModel):
    meter_type: Literal["electricity", "water"]
    currency: Literal["INR"]
    usage: float
    unit: Literal["kWh", "litres"]
    energy_charge: float
    fixed_charge: float
    total_bill: float
    breakdown: list[BillBreakdown]


class CarbonAssumptions(BaseModel):
    electricity_factor_kg_per_kwh: float
    water_factor_kg_per_litre: float
    grade_thresholds_kg: dict[str, float | None]


class CarbonPublic(BaseModel):
    building_id: int | None
    reading_count: int
    from_: datetime | None = Field(alias="from")
    to: datetime | None
    illustrative_only: bool
    electricity_kwh: float
    water_litres: float
    electricity_emissions_kg: float
    water_emissions_kg: float
    total_emissions_kg: float
    grade: Literal["A", "B", "C", "D", "E"]
    assumptions: CarbonAssumptions


class WingRanking(BaseModel):
    rank: int
    name: str
    electricity_kwh_per_person: float
    water_litres_per_person: float
    score: float | None


class LeaderboardPublic(BaseModel):
    building_id: int
    from_: datetime | None = Field(alias="from")
    to: datetime | None
    rankings: list[WingRanking]
    excluded_wings: int
    method: str


class RuleSummary(BaseModel):
    electricity_kwh: float
    previous_electricity_kwh: float
    water_litres: float
    previous_water_litres: float
    active_alerts: int


class RuleInsight(BaseModel):
    title: str
    message: str
    severity: str
    source: str


class RuleInsightsPublic(BaseModel):
    period_start: datetime
    period_end: datetime
    summary: RuleSummary
    insights: list[RuleInsight]


class RecommendationRequest(BaseModel):
    building_id: int | None = Field(default=None, gt=0)
    period_days: int = Field(default=7, ge=1, le=30)


class RecommendationPublic(BaseModel):
    title: str
    action: str


class RecommendationsPublic(BaseModel):
    period_start: datetime
    period_end: datetime
    period_days: int
    scope: str
    summary: RuleSummary
    current_reading_count: int
    previous_reading_count: int
    alert_rules: dict[str, int]
    source: Literal["gemini", "rules"]
    notice: str | None
    recommendations: list[RecommendationPublic]


class TargetCreate(BaseModel):
    building_id: int = Field(gt=0)
    meter_type: Literal["electricity", "water"]
    period_start: date
    period_end: date
    target_usage: float = Field(gt=0, allow_inf_nan=False)


class TargetPublic(TargetCreate):
    id: int
    created_by: int
    created_at: datetime
    actual_usage: float
    reading_count: int
    progress_percent: float
    status: Literal["no_data", "in_progress", "met", "exceeded"]


class TimeseriesPoint(BaseModel):
    timestamp: datetime
    usage: float


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenPublic(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: Literal["resident", "manager", "admin"]
    unit_id: int | None
    building_id: int | None


class UserCreate(NamedInput):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["resident", "manager", "admin"]
    unit_id: int | None = Field(default=None, gt=0)
    building_id: int | None = Field(default=None, gt=0)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or value.startswith("@") or value.endswith("@"):
            raise ValueError("Enter a valid email address")
        return value
