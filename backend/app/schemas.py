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
    status: Literal["new", "acknowledged", "resolved"]


class DashboardSummary(BaseModel):
    electricity_kwh: float
    water_litres: float
    meter_count: int
    active_alerts: int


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
