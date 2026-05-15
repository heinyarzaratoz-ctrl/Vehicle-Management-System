from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, field_serializer, field_validator

from app.core.config import settings
from app.models.entities import AuditType, TripStatus
from app.schemas.common import ORMModel


class TripActionRequest(BaseModel):
    latitude: float
    longitude: float
    odometer_km: float | None = None


class GpsLogCreate(BaseModel):
    latitude: float
    longitude: float
    speed_kph: float | None = None
    heading: float | None = None
    odometer_km: float | None = None
    recorded_at: datetime | None = None

    @field_validator("recorded_at")
    @classmethod
    def apply_business_timezone(cls, value: datetime | None) -> datetime | None:
        if value is None or value.tzinfo is not None:
            return value
        return value.replace(tzinfo=ZoneInfo(settings.app_timezone))


class AuditFlagResponse(ORMModel):
    id: int
    trip_id: int
    flag_type: AuditType
    severity: str
    message: str
    resolved: bool
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> datetime:
        return value.astimezone(ZoneInfo(settings.app_timezone))


class TripResponse(ORMModel):
    id: int
    task_id: int
    scheduled_at: datetime | None = None
    driver_name: str | None = None
    vehicle_plate: str | None = None
    started_at: datetime | None = None
    arrived_at: datetime | None = None
    completed_at: datetime | None = None
    start_kilo: float | None = None
    end_kilo: float | None = None
    actual_distance_km: float
    verified_distance_km: float | None = None
    deviation_percent: float
    status: TripStatus
    route_polyline: dict | None = None
    current_stop_order: int
    total_stops: int
    completion_attachment_name: str | None = None
    completion_attachment_content_type: str | None = None
    completion_attachment_size_bytes: int | None = None

    @field_serializer("scheduled_at", "started_at", "arrived_at", "completed_at")
    def serialize_trip_datetime(self, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.astimezone(ZoneInfo(settings.app_timezone))


class TripStopResponse(BaseModel):
    id: int
    stop_order: int
    name: str
    latitude: float
    longitude: float
    completed_at: datetime | None = None
    actual_arrival_order: int | None = None

    @field_serializer("completed_at")
    def serialize_completed_at(self, value: datetime | None) -> datetime | None:
        return value.astimezone(ZoneInfo(settings.app_timezone)) if value else None


class GpsPointResponse(BaseModel):
    latitude: float
    longitude: float
    speed_kph: float | None = None
    heading: float | None = None
    recorded_at: datetime

    @field_serializer("recorded_at")
    def serialize_recorded_at(self, value: datetime) -> datetime:
        return value.astimezone(ZoneInfo(settings.app_timezone))


class TripDetailResponse(TripResponse):
    task_title: str
    origin_name: str
    destination_name: str
    stops: list[TripStopResponse]
    gps_points: list[GpsPointResponse]
    latest_location: GpsPointResponse | None = None
