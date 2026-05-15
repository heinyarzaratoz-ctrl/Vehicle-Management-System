from fastapi import APIRouter, Depends
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.deps import require_role
from app.db.session import get_db
from app.models.entities import AuditFlag, DriverProfile, Task, TaskStatus, Trip, TripStatus, User, UserRole, Vehicle
from app.schemas.reports import DashboardMetrics, DriverPerformance, MileageReportItem

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/dashboard", response_model=DashboardMetrics)
def dashboard_metrics(db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    return DashboardMetrics(
        active_trips=db.query(Trip).filter(Trip.status.in_([TripStatus.started, TripStatus.arrived])).count(),
        pending_tasks=db.query(Task).filter(Task.status.in_([TaskStatus.pending, TaskStatus.assigned])).count(),
        total_vehicles=db.query(Vehicle).count(),
        unresolved_alerts=db.query(AuditFlag).filter(AuditFlag.resolved.is_(False)).count(),
    )


@router.get("/driver-performance", response_model=list[DriverPerformance])
def driver_performance(db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    rows = (
        db.query(
            DriverProfile.id,
            func.min(User.full_name),
            func.count(Trip.id),
            func.sum(case((Trip.status == TripStatus.completed, 1), else_=0)),
            func.avg(Trip.deviation_percent),
        )
        .join(DriverProfile.user)
        .outerjoin(Task, Task.driver_id == DriverProfile.id)
        .outerjoin(Trip, Trip.task_id == Task.id)
        .group_by(DriverProfile.id)
        .all()
    )
    return [
        DriverPerformance(
            driver_name=row[1],
            total_trips=row[2] or 0,
            completed_trips=row[3] or 0,
            avg_deviation_percent=round(float(row[4] or 0), 2),
        )
        for row in rows
    ]


@router.get("/mileage", response_model=list[MileageReportItem])
def mileage_report(db: Session = Depends(get_db), _: User = Depends(require_role(UserRole.admin))):
    rows = (
        db.query(Trip, Task.title, User.full_name, Vehicle.license_plate)
        .join(Trip.task)
        .join(Task.driver)
        .join(DriverProfile.user)
        .join(Task.vehicle)
        .filter(Trip.status == TripStatus.completed)
        .order_by(Trip.completed_at.desc())
        .all()
    )
    return [
        MileageReportItem(
            trip_id=trip.id,
            task_title=title,
            driver_name=driver_name,
            vehicle_plate=plate,
            verified_distance_km=trip.verified_distance_km or trip.actual_distance_km,
        )
        for trip, title, driver_name, plate in rows
    ]
