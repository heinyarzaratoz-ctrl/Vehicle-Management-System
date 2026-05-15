from pydantic import BaseModel, Field

from app.models.entities import DriverType, UserRole
from app.schemas.common import ORMModel


class VehicleCreate(BaseModel):
    name: str
    ownership: str
    vehicle_category: str
    plate_number: str
    current_kilo: float = 0
    fuel_type: str
    brand: str | None = None
    model: str | None = None
    manufacture_year: int | None = None
    color: str | None = None


class VehicleUpdate(BaseModel):
    name: str
    ownership: str
    vehicle_category: str
    plate_number: str
    current_kilo: float = 0
    fuel_type: str
    brand: str | None = None
    model: str | None = None
    manufacture_year: int | None = None
    color: str | None = None
    is_active: bool = True


class VehicleResponse(BaseModel):
    id: int
    name: str
    ownership: str
    vehicle_category: str | None = None
    plate_number: str
    current_kilo: float
    fuel_type: str | None = None
    brand: str | None = None
    model: str | None = None
    manufacture_year: int | None = None
    color: str | None = None
    is_active: bool


class DriverCreate(BaseModel):
    full_name: str
    driver_type: DriverType
    phone_number: str | None = None
    license_number: str | None = None


class DriverUpdate(BaseModel):
    full_name: str
    driver_type: DriverType
    phone_number: str | None = None
    license_number: str | None = None
    is_active: bool = True


class DriverResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: str
    driver_type: DriverType
    phone_number: str | None = None
    license_number: str | None = None
    is_active: bool


class GeofenceCreate(BaseModel):
    name: str
    latitude: float
    longitude: float
    township: str | None = None
    address: str | None = None
    radius_meters: float


class GeofenceUpdate(BaseModel):
    name: str
    latitude: float
    longitude: float
    township: str | None = None
    address: str | None = None
    radius_meters: float
    is_active: bool = True


class GeofenceResponse(ORMModel):
    id: int
    name: str
    latitude: float
    longitude: float
    township: str | None = None
    address: str | None = None
    radius_meters: float
    is_active: bool


class UserManagementCreate(BaseModel):
    employee_id: str = Field(min_length=1, max_length=80)
    full_name: str
    department: str | None = Field(default=None, max_length=120)
    email: str
    password: str
    role: UserRole
    is_active: bool = True
    driver_type: DriverType | None = None
    phone_number: str | None = None
    license_number: str | None = None


class UserManagementUpdate(BaseModel):
    employee_id: str = Field(min_length=1, max_length=80)
    full_name: str
    department: str | None = Field(default=None, max_length=120)
    email: str
    password: str | None = None
    role: UserRole
    is_active: bool = True
    driver_type: DriverType | None = None
    phone_number: str | None = None
    license_number: str | None = None


class UserManagementResponse(ORMModel):
    id: int
    employee_id: str
    full_name: str
    department: str | None = None
    email: str
    role: UserRole
    is_active: bool
    mapped_driver_id: int | None = None
    mapped_driver_name: str | None = None
    driver_type: DriverType | None = None
    phone_number: str | None = None
    license_number: str | None = None
