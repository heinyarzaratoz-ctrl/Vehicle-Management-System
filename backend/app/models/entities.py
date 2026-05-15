from __future__ import annotations

import enum
from datetime import datetime

from geoalchemy2 import Geography
from sqlalchemy import JSON, Boolean, DateTime, Enum, Float, ForeignKey, Index, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    driver = "driver"
    requestor = "requestor"


class DriverType(str, enum.Enum):
    staff = "staff"
    freelance = "freelance"


class VehicleType(str, enum.Enum):
    internal = "internal"
    external = "external"


class VehicleCategory(str, enum.Enum):
    car = "car"
    bike = "bike"
    truck = "truck"
    bus = "bus"


class FuelType(str, enum.Enum):
    petrol = "petrol"
    diesel = "diesel"
    electric = "electric"


class TaskStatus(str, enum.Enum):
    pending = "pending"
    assigned = "assigned"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"


class TripStatus(str, enum.Enum):
    not_started = "not_started"
    started = "started"
    arrived = "arrived"
    completed = "completed"


class VehicleRequestStatus(str, enum.Enum):
    pending = "pending"
    assigned = "assigned"
    rejected = "rejected"


class AuditType(str, enum.Enum):
    route_deviation = "route_deviation"
    geofence_miss = "geofence_miss"
    mileage_discrepancy = "mileage_discrepancy"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    employee_id: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    driver_profile: Mapped["DriverProfile | None"] = relationship(back_populates="user", uselist=False)
    device_tokens: Mapped[list["UserDeviceToken"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    vehicle_requests: Mapped[list["VehicleRequest"]] = relationship(back_populates="requestor")


class DriverProfile(Base):
    __tablename__ = "drivers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    driver_type: Mapped[DriverType] = mapped_column(Enum(DriverType), nullable=False, default=DriverType.staff)
    phone_number: Mapped[str | None] = mapped_column(String(50))
    license_number: Mapped[str | None] = mapped_column(String(80))

    user: Mapped[User] = relationship(back_populates="driver_profile")
    tasks: Mapped[list["Task"]] = relationship(back_populates="driver")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    vehicle_type: Mapped[VehicleType] = mapped_column(Enum(VehicleType), nullable=False)
    license_plate: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    vehicle_category: Mapped[str | None] = mapped_column(String(30))
    fuel_type: Mapped[str | None] = mapped_column(String(30))
    brand: Mapped[str | None] = mapped_column(String(120))
    model: Mapped[str | None] = mapped_column(String(120))
    manufacture_year: Mapped[int | None] = mapped_column(Integer)
    color: Mapped[str | None] = mapped_column(String(60))
    current_kilo: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    tasks: Mapped[list["Task"]] = relationship(back_populates="vehicle")
    maintenance_logs: Mapped[list["MaintenanceLog"]] = relationship(back_populates="vehicle")


class Geofence(Base):
    __tablename__ = "geofences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    township: Mapped[str | None] = mapped_column(String(120))
    address: Mapped[str | None] = mapped_column(String(255))
    radius_meters: Mapped[float] = mapped_column(Float, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    center: Mapped[str] = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=False)

    tasks: Mapped[list["Task"]] = relationship(back_populates="destination_geofence")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    origin_name: Mapped[str] = mapped_column(String(120), nullable=False)
    origin_address: Mapped[str | None] = mapped_column(String(255))
    origin_latitude: Mapped[float] = mapped_column(Float, nullable=False)
    origin_longitude: Mapped[float] = mapped_column(Float, nullable=False)
    destination_name: Mapped[str] = mapped_column(String(120), nullable=False)
    destination_address: Mapped[str | None] = mapped_column(String(255))
    destination_latitude: Mapped[float] = mapped_column(Float, nullable=False)
    destination_longitude: Mapped[float] = mapped_column(Float, nullable=False)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    estimated_distance_km: Mapped[float | None] = mapped_column(Float)
    status: Mapped[TaskStatus] = mapped_column(Enum(TaskStatus), nullable=False, default=TaskStatus.pending)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), nullable=False)
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"), nullable=False)
    geofence_id: Mapped[int | None] = mapped_column(ForeignKey("geofences.id"))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    vehicle: Mapped[Vehicle] = relationship(back_populates="tasks")
    driver: Mapped[DriverProfile] = relationship(back_populates="tasks")
    destination_geofence: Mapped[Geofence | None] = relationship(back_populates="tasks")
    trip: Mapped["Trip | None"] = relationship(back_populates="task", uselist=False)
    stops: Mapped[list["TaskStop"]] = relationship(back_populates="task", cascade="all, delete-orphan", order_by="TaskStop.stop_order")


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), unique=True, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    arrived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    start_kilo: Mapped[float | None] = mapped_column(Float)
    end_kilo: Mapped[float | None] = mapped_column(Float)
    actual_distance_km: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    verified_distance_km: Mapped[float | None] = mapped_column(Float)
    deviation_percent: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    status: Mapped[TripStatus] = mapped_column(Enum(TripStatus), nullable=False, default=TripStatus.not_started)
    route_polyline: Mapped[dict | None] = mapped_column(JSON)
    current_stop_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    total_stops: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    completion_attachment_path: Mapped[str | None] = mapped_column(String(500))
    completion_attachment_name: Mapped[str | None] = mapped_column(String(255))
    completion_attachment_content_type: Mapped[str | None] = mapped_column(String(120))
    completion_attachment_size_bytes: Mapped[int | None] = mapped_column(Integer)

    task: Mapped[Task] = relationship(back_populates="trip")
    gps_logs: Mapped[list["GpsLog"]] = relationship(back_populates="trip")
    audit_flags: Mapped[list["AuditFlag"]] = relationship(back_populates="trip")


class TaskStop(Base):
    __tablename__ = "task_stops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), nullable=False, index=True)
    stop_order: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geofence_id: Mapped[int | None] = mapped_column(ForeignKey("geofences.id"))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    actual_arrival_order: Mapped[int | None] = mapped_column(Integer)

    task: Mapped[Task] = relationship(back_populates="stops")
    geofence: Mapped[Geofence | None] = relationship()


class GpsLog(Base):
    __tablename__ = "gps_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    speed_kph: Mapped[float | None] = mapped_column(Float)
    heading: Mapped[float | None] = mapped_column(Float)
    odometer_km: Mapped[float | None] = mapped_column(Float)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    point: Mapped[str] = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=False)

    trip: Mapped[Trip] = relationship(back_populates="gps_logs")


class AuditFlag(Base):
    __tablename__ = "audit_flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), nullable=False, index=True)
    flag_type: Mapped[AuditType] = mapped_column(Enum(AuditType), nullable=False)
    severity: Mapped[str] = mapped_column(String(40), nullable=False, default="medium")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    meta_json: Mapped[dict | None] = mapped_column("metadata", JSON)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    trip: Mapped[Trip] = relationship(back_populates="audit_flags")


class MaintenanceLog(Base):
    __tablename__ = "maintenance_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), nullable=False)
    service_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    odometer_km: Mapped[float] = mapped_column(Float, nullable=False)
    cost: Mapped[float | None] = mapped_column(Numeric(10, 2))
    notes: Mapped[str | None] = mapped_column(Text)

    vehicle: Mapped[Vehicle] = relationship(back_populates="maintenance_logs")


class VehicleRequest(Base):
    __tablename__ = "vehicle_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    requestor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    requester_name: Mapped[str | None] = mapped_column(String(120))
    employee_id: Mapped[str | None] = mapped_column(String(80))
    department: Mapped[str | None] = mapped_column(String(120))
    approver_name: Mapped[str | None] = mapped_column(String(120))
    purpose: Mapped[str] = mapped_column(String(180), nullable=False)
    origin_name: Mapped[str] = mapped_column(String(120), nullable=False)
    origin_address: Mapped[str | None] = mapped_column(String(255))
    origin_latitude: Mapped[float | None] = mapped_column(Float)
    origin_longitude: Mapped[float | None] = mapped_column(Float)
    destination_name: Mapped[str] = mapped_column(String(120), nullable=False)
    destination_address: Mapped[str | None] = mapped_column(String(255))
    destination_latitude: Mapped[float | None] = mapped_column(Float)
    destination_longitude: Mapped[float | None] = mapped_column(Float)
    stop_points: Mapped[list | None] = mapped_column(JSON)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    arrival_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    passenger_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    activity_description: Mapped[str | None] = mapped_column(Text)
    requested_vehicle_type: Mapped[str | None] = mapped_column(String(80))
    remark: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    attachment_path: Mapped[str | None] = mapped_column(String(500))
    attachment_name: Mapped[str | None] = mapped_column(String(255))
    attachment_content_type: Mapped[str | None] = mapped_column(String(120))
    attachment_size_bytes: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[VehicleRequestStatus] = mapped_column(Enum(VehicleRequestStatus), nullable=False, default=VehicleRequestStatus.pending)
    assigned_vehicle_id: Mapped[int | None] = mapped_column(ForeignKey("vehicles.id"))
    assigned_driver_id: Mapped[int | None] = mapped_column(ForeignKey("drivers.id"))
    assigned_task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id"))
    admin_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    requestor: Mapped[User] = relationship(back_populates="vehicle_requests")
    assigned_vehicle: Mapped[Vehicle | None] = relationship()
    assigned_driver: Mapped[DriverProfile | None] = relationship()
    assigned_task: Mapped[Task | None] = relationship()


class UserDeviceToken(Base):
    __tablename__ = "user_device_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    token: Mapped[str] = mapped_column(String(512), unique=True, nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(30), nullable=False, default="android")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user: Mapped[User] = relationship(back_populates="device_tokens")


Index("ix_geofences_center", Geofence.center, postgresql_using="gist")
Index("ix_gps_logs_point", GpsLog.point, postgresql_using="gist")
