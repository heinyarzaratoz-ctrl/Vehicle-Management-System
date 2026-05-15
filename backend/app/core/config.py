from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    environment: str = "development"
    debug: bool = False
    app_name: str = "Vehicle Management System API"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/vms"
    db_pool_pre_ping: bool = True
    db_pool_size: int = 10
    db_max_overflow: int = 20
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    osrm_base_url: str = "http://localhost:5000"
    app_timezone: str = "Asia/Yangon"
    default_stop_arrival_radius_meters: float = 150
    trip_attachment_dir: str = "uploads/trip-attachments"
    vehicle_request_attachment_dir: str = "uploads/vehicle-request-attachments"
    max_trip_attachment_bytes: int = 50 * 1024 * 1024
    max_vehicle_request_attachment_bytes: int = 50 * 1024 * 1024
    allowed_upload_extensions: str = "jpg,jpeg,png,pdf"
    storage_backend: str = "local"
    cloudinary_cloud_name: str | None = None
    cloudinary_api_key: str | None = None
    cloudinary_api_secret: str | None = None
    firebase_service_account_path: str | None = None
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    cors_origin_regex: str | None = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
    rate_limit_enabled: bool = True
    auth_rate_limit: str = "10/minute"
    default_rate_limit: str = "120/minute"
    notification_delivery_mode: str = "inline"
    allow_public_registration: bool = False
    seed_data_on_startup: bool = True
    seed_admin_email: str = "admin@vms.local"
    seed_admin_password: str = "Admin123!"
    seed_driver_email: str = "driver@vms.local"
    seed_driver_password: str = "Driver123!"
    seed_requestor_email: str = "requestor@vms.local"
    seed_requestor_password: str = "Requestor123!"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_upload_extension_set(self) -> set[str]:
        return {extension.strip().lower().lstrip(".") for extension in self.allowed_upload_extensions.split(",") if extension.strip()}

    @model_validator(mode="after")
    def validate_secure_defaults(self) -> "Settings":
        if not self.allowed_upload_extension_set:
            raise ValueError("ALLOWED_UPLOAD_EXTENSIONS must contain at least one extension.")
        if self.storage_backend.lower() not in {"local", "cloudinary"}:
            raise ValueError("STORAGE_BACKEND must be local or cloudinary.")
        if self.notification_delivery_mode.lower() not in {"inline", "celery"}:
            raise ValueError("NOTIFICATION_DELIVERY_MODE must be inline or celery.")
        if self.default_stop_arrival_radius_meters <= 0:
            raise ValueError("DEFAULT_STOP_ARRIVAL_RADIUS_METERS must be greater than zero.")
        if self.environment.lower() != "development":
            if self.secret_key == "change-me-in-production":
                raise ValueError("SECRET_KEY must be overridden outside development.")
            if self.debug:
                raise ValueError("DEBUG must be disabled outside development.")
            if self.seed_data_on_startup:
                raise ValueError("SEED_DATA_ON_STARTUP must be false outside development.")
            if self.allow_public_registration:
                raise ValueError("ALLOW_PUBLIC_REGISTRATION must be false outside development.")
            local_origins = [origin for origin in self.cors_origin_list if "localhost" in origin or "127.0.0.1" in origin]
            if local_origins:
                raise ValueError("CORS_ORIGINS must not include localhost outside development.")
            if self.cors_origin_regex and "localhost" in self.cors_origin_regex:
                raise ValueError("CORS_ORIGIN_REGEX must not allow localhost outside development.")
            if self.storage_backend.lower() == "cloudinary" and not (
                self.cloudinary_cloud_name and self.cloudinary_api_key and self.cloudinary_api_secret
            ):
                raise ValueError("Cloudinary credentials are required when STORAGE_BACKEND=cloudinary.")
        return self


settings = Settings()
