import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.deps import require_role
from app.db.session import get_db
from app.models.entities import DriverProfile, Geofence, TaskStop, User, UserRole, Vehicle, VehicleType
from app.schemas.master import (
    DriverCreate,
    DriverResponse,
    DriverUpdate,
    GeofenceCreate,
    GeofenceResponse,
    GeofenceUpdate,
    UserManagementCreate,
    UserManagementResponse,
    UserManagementUpdate,
    VehicleCreate,
    VehicleResponse,
    VehicleUpdate,
)
from app.services.geocoding import resolve_township

router = APIRouter(prefix="/master", tags=["master"])


def _deactivate_device_tokens(user: User) -> None:
    for device_token in user.device_tokens:
        device_token.is_active = False


def _ownership_from_db(value: str) -> str:
    return "ownship" if value == "internal" else "external"


def _ownership_to_db(value: str) -> VehicleType:
    return VehicleType.internal if value == "ownship" else VehicleType.external


def _vehicle_response(vehicle: Vehicle) -> VehicleResponse:
    return VehicleResponse(
        id=vehicle.id,
        name=vehicle.name,
        ownership=_ownership_from_db(vehicle.vehicle_type.value if hasattr(vehicle.vehicle_type, "value") else vehicle.vehicle_type),
        vehicle_category=vehicle.vehicle_category,
        plate_number=vehicle.license_plate,
        current_kilo=vehicle.current_kilo,
        fuel_type=vehicle.fuel_type,
        brand=vehicle.brand,
        model=vehicle.model,
        manufacture_year=vehicle.manufacture_year,
        color=vehicle.color,
        is_active=vehicle.is_active,
    )


def _driver_response(driver: DriverProfile) -> DriverResponse:
    return DriverResponse(
        id=driver.id,
        user_id=driver.user_id,
        full_name=driver.user.full_name,
        email=driver.user.email,
        driver_type=driver.driver_type,
        phone_number=driver.phone_number,
        license_number=driver.license_number,
        is_active=driver.user.is_active,
    )


def _user_management_response(user: User) -> UserManagementResponse:
    return UserManagementResponse(
        id=user.id,
        employee_id=user.employee_id,
        full_name=user.full_name,
        department=user.department,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        mapped_driver_id=user.driver_profile.id if user.driver_profile else None,
        mapped_driver_name=user.driver_profile.user.full_name if user.driver_profile else None,
        driver_type=user.driver_profile.driver_type if user.driver_profile else None,
        phone_number=user.driver_profile.phone_number if user.driver_profile else None,
        license_number=user.driver_profile.license_number if user.driver_profile else None,
    )


def _generated_driver_email() -> str:
    return f"driver-{uuid.uuid4().hex[:16]}@drivers.vms.local"


def _generated_driver_employee_id() -> str:
    return f"DRV-{uuid.uuid4().hex[:12].upper()}"


@router.get("/vehicles", response_model=list[VehicleResponse])
def list_master_vehicles(db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    vehicles = db.query(Vehicle).order_by(Vehicle.name).all()
    return [_vehicle_response(vehicle) for vehicle in vehicles]


@router.post("/vehicles", response_model=VehicleResponse)
def create_vehicle(payload: VehicleCreate, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    if db.query(Vehicle).filter(Vehicle.license_plate == payload.plate_number).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="License plate already exists")
    vehicle = Vehicle(
        name=payload.name,
        vehicle_type=_ownership_to_db(payload.ownership),
        license_plate=payload.plate_number,
        vehicle_category=payload.vehicle_category,
        current_kilo=payload.current_kilo,
        fuel_type=payload.fuel_type,
        brand=payload.brand,
        model=payload.model,
        manufacture_year=payload.manufacture_year,
        color=payload.color,
    )
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return _vehicle_response(vehicle)


@router.put("/vehicles/{vehicle_id}", response_model=VehicleResponse)
def update_vehicle(vehicle_id: int, payload: VehicleUpdate, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")
    duplicate = db.query(Vehicle).filter(Vehicle.license_plate == payload.plate_number, Vehicle.id != vehicle_id).first()
    if duplicate:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="License plate already exists")
    vehicle.name = payload.name
    vehicle.vehicle_type = _ownership_to_db(payload.ownership)
    vehicle.license_plate = payload.plate_number
    vehicle.vehicle_category = payload.vehicle_category
    vehicle.current_kilo = payload.current_kilo
    vehicle.fuel_type = payload.fuel_type
    vehicle.brand = payload.brand
    vehicle.model = payload.model
    vehicle.manufacture_year = payload.manufacture_year
    vehicle.color = payload.color
    vehicle.is_active = payload.is_active
    db.commit()
    db.refresh(vehicle)
    return _vehicle_response(vehicle)


@router.delete("/vehicles/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vehicle(vehicle_id: int, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")
    if vehicle.tasks:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Vehicle is already used in tasks and cannot be deleted")
    db.delete(vehicle)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/drivers", response_model=list[DriverResponse])
def list_master_drivers(db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    drivers = db.query(DriverProfile).join(DriverProfile.user).filter(User.role == UserRole.driver).order_by(User.full_name).all()
    return [_driver_response(driver) for driver in drivers]


@router.post("/drivers", response_model=DriverResponse)
def create_driver(payload: DriverCreate, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    user = User(
        employee_id=_generated_driver_employee_id(),
        full_name=payload.full_name,
        department=None,
        email=_generated_driver_email(),
        hashed_password=get_password_hash(uuid.uuid4().hex),
        role=UserRole.driver,
    )
    db.add(user)
    db.flush()
    driver = DriverProfile(
        user_id=user.id,
        driver_type=payload.driver_type,
        phone_number=payload.phone_number,
        license_number=payload.license_number,
    )
    db.add(driver)
    db.commit()
    db.refresh(driver)
    return _driver_response(driver)


@router.put("/drivers/{driver_id}", response_model=DriverResponse)
def update_driver(driver_id: int, payload: DriverUpdate, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    driver = db.query(DriverProfile).join(DriverProfile.user).filter(DriverProfile.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found")
    driver.user.full_name = payload.full_name
    driver.user.is_active = payload.is_active
    if not payload.is_active:
        _deactivate_device_tokens(driver.user)
    driver.driver_type = payload.driver_type
    driver.phone_number = payload.phone_number
    driver.license_number = payload.license_number
    db.commit()
    db.refresh(driver)
    return _driver_response(driver)


@router.delete("/drivers/{driver_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_driver(driver_id: int, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    driver = db.query(DriverProfile).join(DriverProfile.user).filter(DriverProfile.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found")
    if driver.tasks:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Driver is already used in tasks and cannot be deleted")
    user = driver.user
    db.delete(driver)
    db.flush()
    db.delete(user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/users", response_model=list[UserManagementResponse])
def list_users(db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    users = db.query(User).order_by(User.created_at.desc(), User.id.desc()).all()
    return [_user_management_response(user) for user in users]


@router.post("/users", response_model=UserManagementResponse)
def create_user(payload: UserManagementCreate, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already exists")
    if db.query(User).filter(User.employee_id == payload.employee_id).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User ID already exists")

    user = User(
        employee_id=payload.employee_id,
        full_name=payload.full_name,
        department=payload.department,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        role=payload.role,
        is_active=payload.is_active,
    )
    db.add(user)
    db.flush()

    if payload.role == UserRole.driver:
        db.add(
            DriverProfile(
                user_id=user.id,
                driver_type=payload.driver_type or "staff",
                phone_number=payload.phone_number,
                license_number=payload.license_number,
            )
        )

    db.commit()
    db.refresh(user)
    return _user_management_response(user)


@router.put("/users/{user_id}", response_model=UserManagementResponse)
def update_user(user_id: int, payload: UserManagementUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_role(UserRole.admin))):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    duplicate = db.query(User).filter(User.email == payload.email, User.id != user_id).first()
    if duplicate:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already exists")
    duplicate_employee_id = db.query(User).filter(User.employee_id == payload.employee_id, User.id != user_id).first()
    if duplicate_employee_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User ID already exists")

    if current_user.id == user.id and payload.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Your own account must remain admin")
    if current_user.id == user.id and not payload.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot deactivate your own account")

    user.full_name = payload.full_name
    user.employee_id = payload.employee_id
    user.department = payload.department
    user.email = payload.email
    user.role = payload.role
    user.is_active = payload.is_active
    if payload.password:
        user.hashed_password = get_password_hash(payload.password)
    if not payload.is_active:
        _deactivate_device_tokens(user)

    if payload.role == UserRole.driver:
        if user.driver_profile:
            user.driver_profile.driver_type = payload.driver_type or user.driver_profile.driver_type
            user.driver_profile.phone_number = payload.phone_number
            user.driver_profile.license_number = payload.license_number
        else:
            db.add(
                DriverProfile(
                    user_id=user.id,
                    driver_type=payload.driver_type or "staff",
                    phone_number=payload.phone_number,
                    license_number=payload.license_number,
                )
            )
    elif user.driver_profile:
        if user.driver_profile.tasks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This user is linked to driver tasks and cannot be converted",
            )
        db.delete(user.driver_profile)
        db.flush()

    db.commit()
    db.refresh(user)
    return _user_management_response(user)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_role(UserRole.admin))):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot delete your own account")
    if user.vehicle_requests:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User has vehicle requests and cannot be deleted")
    if user.driver_profile and user.driver_profile.tasks:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User is already used in tasks and cannot be deleted")
    if user.driver_profile:
        db.delete(user.driver_profile)
        db.flush()
    db.delete(user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/geofences", response_model=list[GeofenceResponse])
def list_master_geofences(db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    return db.query(Geofence).order_by(Geofence.name).all()


@router.get("/geofences/resolve-township")
def get_township(latitude: float, longitude: float, _: User = Depends(require_role(UserRole.admin))):
    return {"township": resolve_township(latitude, longitude)}


@router.post("/geofences", response_model=GeofenceResponse)
def create_geofence(payload: GeofenceCreate, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    township = payload.township or resolve_township(payload.latitude, payload.longitude)
    geofence = Geofence(
        **payload.model_dump(exclude={"township"}),
        township=township,
        center=f"SRID=4326;POINT({payload.longitude} {payload.latitude})",
    )
    db.add(geofence)
    db.commit()
    db.refresh(geofence)
    return geofence


@router.put("/geofences/{geofence_id}", response_model=GeofenceResponse)
def update_geofence(geofence_id: int, payload: GeofenceUpdate, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    geofence = db.query(Geofence).filter(Geofence.id == geofence_id).first()
    if not geofence:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Geofence not found")
    geofence.name = payload.name
    geofence.latitude = payload.latitude
    geofence.longitude = payload.longitude
    geofence.township = payload.township or resolve_township(payload.latitude, payload.longitude)
    geofence.address = payload.address
    geofence.radius_meters = payload.radius_meters
    geofence.is_active = payload.is_active
    geofence.center = f"SRID=4326;POINT({payload.longitude} {payload.latitude})"
    db.commit()
    db.refresh(geofence)
    return geofence


@router.delete("/geofences/{geofence_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_geofence(geofence_id: int, db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    geofence = db.query(Geofence).filter(Geofence.id == geofence_id).first()
    if not geofence:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Geofence not found")
    if geofence.tasks or db.query(TaskStop).filter(TaskStop.geofence_id == geofence_id).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geofence is already used in tasks and cannot be deleted")
    db.delete(geofence)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
