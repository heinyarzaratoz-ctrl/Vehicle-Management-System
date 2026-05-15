from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_serializer, field_validator

from app.core.config import settings
from app.models.entities import VehicleRequestStatus
from app.schemas.common import ORMModel
from app.schemas.task import TaskCreate


class VehicleRequestCreate(BaseModel):
    requester_name: str | None = Field(default=None, max_length=120)
    employee_id: str | None = Field(default=None, max_length=80)
    department: str | None = Field(default=None, max_length=120)
    approver_name: str | None = Field(default=None, max_length=120)
    purpose: str = Field(min_length=1, max_length=180)
    origin_name: str = Field(min_length=1, max_length=120)
    origin_address: str | None = None
    origin_latitude: float | None = None
    origin_longitude: float | None = None
    destination_name: str = Field(min_length=1, max_length=120)
    destination_address: str | None = None
    destination_latitude: float | None = None
    destination_longitude: float | None = None
    stop_points: list[str] | None = None
    requested_at: datetime
    arrival_at: datetime | None = None
    passenger_count: int = Field(default=1, ge=1)
    activity_description: str | None = None
    requested_vehicle_type: str | None = Field(default=None, max_length=80)
    remark: str | None = None
    notes: str | None = None

    @field_validator("requested_at", "arrival_at")
    @classmethod
    def apply_business_timezone(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return value
        if value.tzinfo is not None:
            return value
        return value.replace(tzinfo=ZoneInfo(settings.app_timezone))


class VehicleRequestAssignment(BaseModel):
    request_ids: list[int] = Field(min_length=1)
    vehicle_id: int
    driver_id: int
    admin_note: str | None = None


class VehicleRequestTaskAssignment(BaseModel):
    request_ids: list[int] = Field(min_length=1)
    task: TaskCreate
    admin_note: str | None = None


class VehicleRequestRejection(BaseModel):
    request_ids: list[int] = Field(min_length=1)
    admin_note: str | None = None


class VehicleRequestResponse(ORMModel):
    id: int
    requestor_name: str | None = None
    requestor_email: str | None = None
    requester_name: str | None = None
    employee_id: str | None = None
    department: str | None = None
    approver_name: str | None = None
    purpose: str
    origin_name: str
    origin_address: str | None = None
    destination_name: str
    destination_address: str | None = None
    stop_points: list[str] | None = None
    requested_at: datetime
    arrival_at: datetime | None = None
    passenger_count: int
    activity_description: str | None = None
    requested_vehicle_type: str | None = None
    remark: str | None = None
    notes: str | None = None
    attachment_name: str | None = None
    attachment_size_bytes: int | None = None
    status: VehicleRequestStatus
    assigned_vehicle_name: str | None = None
    assigned_vehicle_plate: str | None = None
    assigned_driver_name: str | None = None
    assigned_driver_phone: str | None = None
    assigned_task_id: int | None = None
    assigned_task_status: str | None = None
    assigned_trip_status: str | None = None
    admin_note: str | None = None

    @field_serializer("requested_at", "arrival_at")
    def serialize_requested_at(self, value: datetime | None) -> datetime | None:
        return value.astimezone(ZoneInfo(settings.app_timezone)) if value else None
