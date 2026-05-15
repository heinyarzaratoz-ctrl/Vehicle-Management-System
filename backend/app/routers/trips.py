from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.deps import get_current_user
from app.db.session import get_db
from app.models.entities import User
from app.schemas.trip import GpsLogCreate, TripActionRequest, TripDetailResponse, TripResponse
from app.services.trip_lifecycle_service import TripLifecycleService

router = APIRouter(prefix="/trips", tags=["trips"])


@router.get("", response_model=list[TripResponse])
def list_trips(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = TripLifecycleService(db)
    return service.list_trips(current_user)


@router.get("/{trip_id}", response_model=TripDetailResponse)
def get_trip_detail(trip_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = TripLifecycleService(db)
    return service.get_trip_detail(trip_id, current_user)


@router.post("/{trip_id}/start", response_model=TripResponse)
def start_trip(trip_id: int, payload: TripActionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = TripLifecycleService(db)
    return service.start_trip(trip_id, payload, current_user)


@router.post("/{trip_id}/arrive", response_model=TripResponse)
def arrive_trip(trip_id: int, payload: TripActionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = TripLifecycleService(db)
    return service.arrive_trip(trip_id, payload, current_user)


@router.post("/{trip_id}/stops/{stop_id}/arrive", response_model=TripResponse)
def arrive_trip_stop(
    trip_id: int,
    stop_id: int,
    payload: TripActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = TripLifecycleService(db)
    return service.arrive_trip_stop(trip_id, stop_id, payload, current_user)


@router.post("/{trip_id}/complete", response_model=TripResponse)
def complete_trip(trip_id: int, payload: TripActionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = TripLifecycleService(db)
    return service.complete_trip(trip_id, payload, current_user)


@router.post("/{trip_id}/complete-submission", response_model=TripResponse)
def complete_trip_submission(
    trip_id: int,
    latitude: float = Form(...),
    longitude: float = Form(...),
    odometer_km: float = Form(...),
    attachment: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = TripLifecycleService(db)
    return service.complete_trip_with_attachment(
        trip_id,
        latitude=latitude,
        longitude=longitude,
        odometer_km=odometer_km,
        attachment=attachment,
        current_user=current_user,
    )


@router.post("/{trip_id}/gps")
def log_gps(trip_id: int, payload: GpsLogCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    service = TripLifecycleService(db)
    return service.log_gps(trip_id, payload, current_user)
