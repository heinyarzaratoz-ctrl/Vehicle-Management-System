import json
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.entities import DriverProfile, Task, User, UserRole, Vehicle, VehicleRequest, VehicleRequestStatus
from app.schemas.vehicle_request import (
    VehicleRequestAssignment,
    VehicleRequestCreate,
    VehicleRequestRejection,
    VehicleRequestResponse,
    VehicleRequestTaskAssignment,
)
from app.services.notifications import dispatch_push_to_user
from app.services.storage import store_upload_file
from app.services.task_assignment_service import TaskAssignmentService

router = APIRouter(prefix="/vehicle-requests", tags=["vehicle-requests"])
logger = logging.getLogger(__name__)


def _optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _parse_datetime(value: str | None, field_name: str, required: bool = False) -> datetime | None:
    if not value:
        if required:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_name} is required")
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_name} must be an ISO datetime") from exc


def _parse_stop_points(value: str | None) -> list[str] | None:
    if not value:
        return None
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except json.JSONDecodeError:
        pass
    return [item.strip() for item in value.splitlines() if item.strip()]


async def _store_attachment(request_id: int, attachment: UploadFile | None) -> dict[str, str | int] | None:
    if not attachment or not attachment.filename:
        return None

    attachment_meta = store_upload_file(
        attachment,
        local_dir=settings.vehicle_request_attachment_dir,
        stored_name_prefix=f"request-{request_id}",
        max_bytes=settings.max_vehicle_request_attachment_bytes,
    )
    return {
        "attachment_path": str(attachment_meta["path"]),
        "attachment_name": str(attachment_meta["name"]),
        "attachment_content_type": str(attachment_meta["content_type"]),
        "attachment_size_bytes": int(attachment_meta["size_bytes"]),
    }


def _response(item: VehicleRequest) -> VehicleRequestResponse:
    return VehicleRequestResponse(
        id=item.id,
        requestor_name=item.requestor.full_name if item.requestor else None,
        requestor_email=item.requestor.email if item.requestor else None,
        requester_name=item.requester_name,
        employee_id=item.employee_id,
        department=item.department,
        approver_name=item.approver_name,
        purpose=item.purpose,
        origin_name=item.origin_name,
        origin_address=item.origin_address,
        destination_name=item.destination_name,
        destination_address=item.destination_address,
        stop_points=item.stop_points,
        requested_at=item.requested_at,
        arrival_at=item.arrival_at,
        passenger_count=item.passenger_count,
        activity_description=item.activity_description,
        requested_vehicle_type=item.requested_vehicle_type,
        remark=item.remark,
        notes=item.notes,
        attachment_name=item.attachment_name,
        attachment_size_bytes=item.attachment_size_bytes,
        status=item.status,
        assigned_vehicle_name=item.assigned_vehicle.name if item.assigned_vehicle else None,
        assigned_vehicle_plate=item.assigned_vehicle.license_plate if item.assigned_vehicle else None,
        assigned_driver_name=item.assigned_driver.user.full_name if item.assigned_driver and item.assigned_driver.user else None,
        assigned_driver_phone=item.assigned_driver.phone_number if item.assigned_driver else None,
        assigned_task_id=item.assigned_task_id,
        assigned_task_status=item.assigned_task.status.value if item.assigned_task else None,
        assigned_trip_status=item.assigned_task.trip.status.value if item.assigned_task and item.assigned_task.trip else None,
        admin_note=item.admin_note,
    )


def _load_requests_by_ids(db: Session, request_ids: list[int]) -> list[VehicleRequest]:
    requests = (
        db.query(VehicleRequest)
        .filter(VehicleRequest.id.in_(request_ids))
        .order_by(VehicleRequest.requested_at.asc())
        .all()
    )
    if len(requests) != len(set(request_ids)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or more vehicle requests were not found")
    return requests


@router.get("", response_model=list[VehicleRequestResponse])
def list_vehicle_requests(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = (
        db.query(VehicleRequest)
        .options(
            joinedload(VehicleRequest.requestor),
            joinedload(VehicleRequest.assigned_vehicle),
            joinedload(VehicleRequest.assigned_driver).joinedload(DriverProfile.user),
            joinedload(VehicleRequest.assigned_task).joinedload(Task.trip),
        )
        .order_by(VehicleRequest.requested_at.desc())
    )
    if current_user.role == UserRole.requestor:
        query = query.filter(VehicleRequest.requestor_id == current_user.id)
    elif current_user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only requestors and admins can view vehicle requests")
    return [_response(item) for item in query.all()]


@router.post("", response_model=VehicleRequestResponse)
def create_vehicle_request(
    payload: VehicleRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.requestor)),
):
    request_data = payload.model_dump()
    request_data["requester_name"] = current_user.full_name
    request_data["employee_id"] = current_user.employee_id
    request_data["department"] = current_user.department
    item = VehicleRequest(
        requestor_id=current_user.id,
        **request_data,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _response(item)


@router.post("/form", response_model=VehicleRequestResponse)
async def create_vehicle_request_form(
    purpose: str = Form(...),
    origin_name: str = Form(...),
    destination_name: str = Form(...),
    stop_points: str | None = Form(None),
    requested_at: str = Form(...),
    arrival_at: str | None = Form(None),
    passenger_count: int = Form(1),
    requested_vehicle_type: str | None = Form(None),
    remark: str | None = Form(None),
    attachment: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.requestor)),
):
    payload = VehicleRequestCreate(
        requester_name=current_user.full_name,
        employee_id=current_user.employee_id,
        department=current_user.department,
        purpose=purpose,
        origin_name=origin_name,
        destination_name=destination_name,
        stop_points=_parse_stop_points(stop_points),
        requested_at=_parse_datetime(requested_at, "scheduled date and time", required=True),
        arrival_at=_parse_datetime(arrival_at, "arrival date and time"),
        passenger_count=passenger_count,
        requested_vehicle_type=_optional_text(requested_vehicle_type),
        remark=_optional_text(remark),
    )
    item = VehicleRequest(requestor_id=current_user.id, **payload.model_dump())
    db.add(item)
    db.flush()
    attachment_meta = await _store_attachment(item.id, attachment)
    if attachment_meta:
        for field, value in attachment_meta.items():
            setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return _response(item)


@router.post("/assign", response_model=list[VehicleRequestResponse])
def assign_vehicle_requests(
    payload: VehicleRequestAssignment,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    if not payload.request_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Select at least one vehicle request")

    vehicle = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id, Vehicle.is_active.is_(True)).first()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found or inactive")

    driver = (
        db.query(DriverProfile)
        .join(DriverProfile.user)
        .filter(DriverProfile.id == payload.driver_id, User.role == UserRole.driver, User.is_active.is_(True))
        .first()
    )
    if not driver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Driver not found or inactive")

    requests = _load_requests_by_ids(db, payload.request_ids)
    if any(item.status != VehicleRequestStatus.pending for item in requests):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending vehicle requests can be assigned")

    for item in requests:
        item.status = VehicleRequestStatus.assigned
        item.assigned_vehicle_id = vehicle.id
        item.assigned_driver_id = driver.id
        item.admin_note = payload.admin_note

    db.commit()
    for item in requests:
        db.refresh(item)
        dispatch_push_to_user(
            db,
            item.requestor_id,
            title="Vehicle request assigned",
            body=f"{vehicle.license_plate} assigned with {driver.user.full_name}.",
            data={"vehicle_request_id": str(item.id), "type": "vehicle_request_assigned"},
        )
    return [_response(item) for item in requests]


@router.post("/assign-task", response_model=list[VehicleRequestResponse])
def assign_vehicle_requests_to_task(
    payload: VehicleRequestTaskAssignment,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.admin)),
):
    requests = _load_requests_by_ids(db, payload.request_ids)
    if any(item.status != VehicleRequestStatus.pending for item in requests):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending vehicle requests can be assigned")

    try:
        task = TaskAssignmentService(db).create_task(payload.task, current_user)
        for item in requests:
            item.status = VehicleRequestStatus.assigned
            item.assigned_vehicle_id = task.vehicle_id
            item.assigned_driver_id = task.driver_id
            item.assigned_task_id = task.id
            item.admin_note = payload.admin_note

        db.commit()
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to assign vehicle requests to a task.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Vehicle request assignment failed while saving the task. Run database migrations and check the backend console.",
        ) from exc

    for item in requests:
        db.refresh(item)
        dispatch_push_to_user(
            db,
            item.requestor_id,
            title="Vehicle request assigned",
            body=f"{task.vehicle.license_plate} assigned with {task.driver.user.full_name}.",
            data={"vehicle_request_id": str(item.id), "task_id": str(task.id), "type": "vehicle_request_assigned"},
        )
    return [_response(item) for item in requests]


@router.post("/reject", response_model=list[VehicleRequestResponse])
def reject_vehicle_requests(
    payload: VehicleRequestRejection,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(UserRole.admin)),
):
    requests = _load_requests_by_ids(db, payload.request_ids)
    if any(item.status != VehicleRequestStatus.pending for item in requests):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending vehicle requests can be rejected")

    for item in requests:
        item.status = VehicleRequestStatus.rejected
        item.assigned_vehicle_id = None
        item.assigned_driver_id = None
        item.assigned_task_id = None
        item.admin_note = payload.admin_note

    db.commit()
    for item in requests:
        db.refresh(item)
        dispatch_push_to_user(
            db,
            item.requestor_id,
            title="Vehicle request rejected",
            body=payload.admin_note or "Your vehicle request was not approved.",
            data={"vehicle_request_id": str(item.id), "type": "vehicle_request_rejected"},
        )
    return [_response(item) for item in requests]
