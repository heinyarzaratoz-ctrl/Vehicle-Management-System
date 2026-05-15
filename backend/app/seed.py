from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.entities import DriverProfile, DriverType, Geofence, User, UserRole, Vehicle, VehicleType


def _enum_has_value(db: Session, enum_name: str, enum_value: str) -> bool:
    return bool(
        db.execute(
            text(
                """
                select 1
                from pg_enum
                join pg_type on pg_enum.enumtypid = pg_type.oid
                where pg_type.typname = :enum_name and pg_enum.enumlabel = :enum_value
                """
            ),
            {"enum_name": enum_name, "enum_value": enum_value},
        ).first()
    )


def seed_initial_data(db: Session) -> None:
    if not settings.seed_data_on_startup:
        return

    if not db.query(User).filter(User.email == settings.seed_admin_email).first():
        db.add(
            User(
                employee_id="USR-ADMIN",
                full_name="System Admin",
                department="Administration",
                email=settings.seed_admin_email,
                hashed_password=get_password_hash(settings.seed_admin_password),
                role=UserRole.admin,
            )
        )

    if not db.query(User).filter(User.email == settings.seed_driver_email).first():
        driver_user = User(
            employee_id="USR-DRIVER",
            full_name="Sample Driver",
            department="Transport",
            email=settings.seed_driver_email,
            hashed_password=get_password_hash(settings.seed_driver_password),
            role=UserRole.driver,
        )
        db.add(driver_user)
        db.flush()
        db.add(
            DriverProfile(
                user_id=driver_user.id,
                driver_type=DriverType.staff,
                phone_number="+95 900000001",
                license_number="DRV-001",
            )
        )

    if _enum_has_value(db, "userrole", UserRole.requestor.value) and not db.query(User).filter(User.email == settings.seed_requestor_email).first():
        db.add(
            User(
                employee_id="USR-REQUESTOR",
                full_name="Sample Requestor",
                department="Marketing",
                email=settings.seed_requestor_email,
                hashed_password=get_password_hash(settings.seed_requestor_password),
                role=UserRole.requestor,
            )
        )

    for email, department in (
        (settings.seed_admin_email, "Administration"),
        (settings.seed_driver_email, "Transport"),
        (settings.seed_requestor_email, "Marketing"),
    ):
        seed_user = db.query(User).filter(User.email == email).first()
        if seed_user and not seed_user.department:
            seed_user.department = department

    sample_vehicle = db.query(Vehicle).filter(Vehicle.license_plate == "YGN-1234").first()
    if not sample_vehicle:
        db.add(
            Vehicle(
                name="Delivery Van 01",
                vehicle_type=VehicleType.internal,
                license_plate="YGN-1234",
                vehicle_category="truck",
                fuel_type="diesel",
                brand="Toyota",
                model="Hiace",
                manufacture_year=2020,
                color="White",
                current_kilo=41250,
            )
        )
    else:
        sample_vehicle.vehicle_category = sample_vehicle.vehicle_category or "truck"
        sample_vehicle.fuel_type = sample_vehicle.fuel_type or "diesel"
        sample_vehicle.brand = sample_vehicle.brand or "Toyota"
        sample_vehicle.model = sample_vehicle.model or "Hiace"
        sample_vehicle.manufacture_year = sample_vehicle.manufacture_year or 2020
        sample_vehicle.color = sample_vehicle.color or "White"

    if not db.query(Geofence).filter(Geofence.name == "Main Warehouse").first():
        db.add(
            Geofence(
                name="Main Warehouse",
                latitude=16.8661,
                longitude=96.1951,
                radius_meters=150,
                center="SRID=4326;POINT(96.1951 16.8661)",
            )
        )

    db.commit()
