from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.deps import get_current_user
from app.db.session import get_db
from app.models.entities import DriverProfile, Geofence, User, UserRole, Vehicle

router = APIRouter(prefix="/lookups", tags=["lookups"])


@router.get("/vehicles")
def list_vehicles(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    vehicles = db.query(Vehicle).filter(Vehicle.is_active.is_(True)).order_by(Vehicle.name).all()
    return [
        {
            "id": vehicle.id,
            "name": vehicle.name,
            "license_plate": vehicle.license_plate,
            "model": vehicle.model,
            "vehicle_type": vehicle.vehicle_category or "car",
            "ownership": "ownship" if (vehicle.vehicle_type.value if hasattr(vehicle.vehicle_type, "value") else vehicle.vehicle_type) == "internal" else "external",
            "current_kilo": vehicle.current_kilo,
            "brand": vehicle.brand,
            "fuel_type": vehicle.fuel_type,
        }
        for vehicle in vehicles
    ]


@router.get("/drivers")
def list_drivers(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    drivers = (
        db.query(DriverProfile)
        .join(DriverProfile.user)
        .filter(User.is_active.is_(True), User.role == UserRole.driver)
        .order_by(User.full_name)
        .all()
    )
    return [
        {
            "id": driver.id,
            "full_name": driver.user.full_name,
            "driver_type": driver.driver_type,
            "phone_number": driver.phone_number,
            "license_number": driver.license_number,
        }
        for driver in drivers
    ]


@router.get("/geofences")
def list_geofences(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    geofences = db.query(Geofence).filter(Geofence.is_active.is_(True)).order_by(Geofence.name).all()
    return [
        {
            "id": geofence.id,
            "name": geofence.name,
            "latitude": geofence.latitude,
            "longitude": geofence.longitude,
            "address": geofence.address,
            "township": geofence.township,
            "radius_meters": geofence.radius_meters,
        }
        for geofence in geofences
    ]
