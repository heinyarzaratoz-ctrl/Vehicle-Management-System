from pydantic import AliasChoices, BaseModel, Field

from app.models.entities import DriverType, UserRole
from app.schemas.common import ORMModel


class LoginRequest(BaseModel):
    email: str = Field(validation_alias=AliasChoices("email", "username"))
    password: str


class RegisterRequest(BaseModel):
    employee_id: str | None = None
    full_name: str
    department: str | None = None
    email: str
    password: str
    role: UserRole
    driver_type: DriverType | None = None
    phone_number: str | None = None
    license_number: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class DeviceTokenRequest(BaseModel):
    token: str
    platform: str = "android"


class UserResponse(ORMModel):
    id: int
    employee_id: str | None = None
    full_name: str
    department: str | None = None
    email: str
    role: UserRole
    is_active: bool
