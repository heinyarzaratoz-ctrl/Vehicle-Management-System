from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, field_serializer, field_validator

from app.core.config import settings
from app.models.entities import TaskStatus
from app.schemas.common import ORMModel


class TaskStopInput(BaseModel):
    name: str
    address: str | None = None
    latitude: float
    longitude: float
    geofence_id: int | None = None


class TaskStopResponse(ORMModel):
    id: int
    stop_order: int
    name: str
    address: str | None = None
    latitude: float
    longitude: float
    geofence_id: int | None = None
    completed_at: datetime | None = None
    actual_arrival_order: int | None = None

    @field_serializer("completed_at")
    def serialize_completed_at(self, value: datetime | None) -> datetime | None:
        return value.astimezone(ZoneInfo(settings.app_timezone)) if value else None


class TaskCreate(BaseModel):
    title: str
    description: str | None = None
    origin_name: str
    origin_address: str | None = None
    origin_latitude: float
    origin_longitude: float
    destination_name: str
    destination_address: str | None = None
    destination_latitude: float
    destination_longitude: float
    scheduled_at: datetime | None = None
    vehicle_id: int
    driver_id: int
    geofence_id: int | None = None
    estimated_distance_km: float | None = None
    stops: list[TaskStopInput] = []

    @field_validator("scheduled_at")
    @classmethod
    def apply_business_timezone(cls, value: datetime | None) -> datetime | None:
        if value is None or value.tzinfo is not None:
            return value
        return value.replace(tzinfo=ZoneInfo(settings.app_timezone))


class TaskUpdate(TaskCreate):
    pass


class TaskResponse(ORMModel):
    id: int
    title: str
    description: str | None = None
    origin_name: str
    origin_address: str | None = None
    destination_name: str
    destination_address: str | None = None
    origin_latitude: float
    origin_longitude: float
    destination_latitude: float
    destination_longitude: float
    scheduled_at: datetime | None = None
    estimated_distance_km: float | None = None
    status: TaskStatus
    vehicle_id: int
    driver_id: int
    geofence_id: int | None = None
    created_by_id: int
    stops: list[TaskStopResponse] = []

    @field_serializer("scheduled_at")
    def serialize_scheduled_at(self, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.astimezone(ZoneInfo(settings.app_timezone))
