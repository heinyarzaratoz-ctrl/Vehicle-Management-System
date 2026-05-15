from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from starlette.datastructures import UploadFile
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.entities import AuditFlag, AuditType, DriverProfile, GpsLog, Task, TaskStatus, TaskStop, Trip, TripStatus, User, UserRole
from app.realtime.gps_events import publish_trip_location
from app.schemas.trip import GpsLogCreate, GpsPointResponse, TripActionRequest, TripDetailResponse, TripResponse, TripStopResponse
from app.services.geo import haversine_distance_km
from app.services.osrm import get_route_summary
from app.services.storage import store_upload_file


class TripLifecycleService:
    def __init__(self, db: Session):
        self.db = db

    def list_trips(self, current_user: User) -> list[TripResponse]:
        query = self.db.query(Trip).join(Trip.task).order_by(Trip.id.desc())
        if current_user.role == UserRole.driver:
            driver = self.db.query(DriverProfile).filter(DriverProfile.user_id == current_user.id).first()
            if not driver:
                return []
            query = query.filter(Task.driver_id == driver.id)
        elif current_user.role != UserRole.admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins and drivers can view trips")
        return [self.serialize_trip(trip) for trip in query.all()]

    def get_trip_detail(self, trip_id: int, current_user: User) -> TripDetailResponse:
        trip = self._get_trip_for_user(trip_id, current_user)
        if self._ensure_route_summary(trip):
            self.db.commit()
            self.db.refresh(trip)
        return self.serialize_trip_detail(trip)

    def start_trip(self, trip_id: int, payload: TripActionRequest, current_user: User) -> TripResponse:
        trip = self._get_trip_for_user(trip_id, current_user)
        trip.status = TripStatus.started if self._intermediate_stops(trip) else TripStatus.arrived
        trip.started_at = datetime.now(UTC)
        if trip.status == TripStatus.arrived:
            trip.arrived_at = trip.started_at
        trip.start_kilo = payload.odometer_km
        trip.task.status = TaskStatus.in_progress
        self.db.commit()
        self.db.refresh(trip)
        return self.serialize_trip(trip)

    def arrive_trip(self, trip_id: int, payload: TripActionRequest, current_user: User) -> TripResponse:
        trip = self._get_trip_for_user(trip_id, current_user)
        stop = self._next_incomplete_stop(trip)
        if not stop:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="All stops are already completed")
        return self._record_stop_arrival(trip, stop, payload)

    def arrive_trip_stop(self, trip_id: int, stop_id: int, payload: TripActionRequest, current_user: User) -> TripResponse:
        trip = self._get_trip_for_user(trip_id, current_user)
        stop = next((item for item in trip.task.stops if item.id == stop_id), None)
        if not stop:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stop not found for this trip")
        return self._record_stop_arrival(trip, stop, payload)

    def _record_stop_arrival(self, trip: Trip, stop: TaskStop, payload: TripActionRequest) -> TripResponse:
        if trip.status == TripStatus.not_started:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Start the trip before recording stop arrivals")
        if trip.status == TripStatus.completed:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Completed trips cannot be updated")
        intermediate_stop_ids = {item.id for item in self._intermediate_stops(trip)}
        if stop.id not in intermediate_stop_ids:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Arrival can be recorded only for intermediate stops")
        if stop.completed_at is not None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This stop is already completed")

        self._guard_arrival_inside_radius(trip, stop, payload)
        arrival_time = datetime.now(UTC)

        completed_orders = [item.actual_arrival_order or 0 for item in trip.task.stops if item.completed_at is not None]
        stop.completed_at = arrival_time
        stop.actual_arrival_order = max(completed_orders, default=0) + 1

        next_stop = self._next_incomplete_stop(trip)
        if next_stop:
            trip.current_stop_order = next_stop.stop_order
            trip.status = TripStatus.started
        else:
            trip.status = TripStatus.arrived
            trip.arrived_at = arrival_time
            trip.current_stop_order = trip.total_stops
        self.db.commit()
        return self.serialize_trip(trip)

    def _guard_arrival_inside_radius(self, trip: Trip, stop: TaskStop, payload: TripActionRequest) -> None:
        geofence = stop.geofence
        target_latitude = geofence.latitude if geofence else stop.latitude
        target_longitude = geofence.longitude if geofence else stop.longitude
        radius_meters = geofence.radius_meters if geofence else settings.default_stop_arrival_radius_meters
        self._guard_point_inside_radius(
            trip,
            latitude=payload.latitude,
            longitude=payload.longitude,
            target_latitude=target_latitude,
            target_longitude=target_longitude,
            radius_meters=radius_meters,
            message_prefix="Arrival attempted",
            meta_json={
                "stop_id": stop.id,
                "geofence_id": geofence.id if geofence else None,
                "validation_target": "stop_geofence",
            },
        )

    def complete_trip(self, trip_id: int, payload: TripActionRequest, current_user: User) -> TripResponse:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use complete-submission with final odometer and attachment",
        )

    def complete_trip_with_attachment(
        self,
        trip_id: int,
        *,
        latitude: float,
        longitude: float,
        odometer_km: float,
        attachment: UploadFile,
        current_user: User,
    ) -> TripResponse:
        trip = self._get_trip_for_user(trip_id, current_user)
        self._guard_trip_completable(trip)
        self._guard_completion_inside_radius(trip, latitude=latitude, longitude=longitude)
        if not attachment or not attachment.filename:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Completion attachment is required")
        attachment_meta = self._store_completion_attachment(trip.id, attachment)
        return self._complete_trip(trip, odometer_km, attachment_meta)

    def _guard_completion_inside_radius(self, trip: Trip, *, latitude: float, longitude: float) -> None:
        final_stop = self._final_stop(trip)
        geofence = final_stop.geofence if final_stop and final_stop.geofence else trip.task.destination_geofence
        target_latitude = geofence.latitude if geofence else (final_stop.latitude if final_stop else trip.task.destination_latitude)
        target_longitude = geofence.longitude if geofence else (final_stop.longitude if final_stop else trip.task.destination_longitude)
        radius_meters = geofence.radius_meters if geofence else settings.default_stop_arrival_radius_meters
        self._guard_point_inside_radius(
            trip,
            latitude=latitude,
            longitude=longitude,
            target_latitude=target_latitude,
            target_longitude=target_longitude,
            radius_meters=radius_meters,
            message_prefix="Trip completion attempted",
            meta_json={
                "stop_id": final_stop.id if final_stop else None,
                "geofence_id": geofence.id if geofence else None,
                "validation_target": "destination_geofence",
            },
        )

    def _guard_point_inside_radius(
        self,
        trip: Trip,
        *,
        latitude: float,
        longitude: float,
        target_latitude: float,
        target_longitude: float,
        radius_meters: float,
        message_prefix: str,
        meta_json: dict,
    ) -> None:
        distance_meters = haversine_distance_km(
            latitude,
            longitude,
            target_latitude,
            target_longitude,
        ) * 1000

        if distance_meters <= radius_meters:
            return

        self.db.add(
            AuditFlag(
                trip_id=trip.id,
                flag_type=AuditType.geofence_miss,
                severity="high",
                message=f"{message_prefix} {round(distance_meters, 2)}m outside allowed geofence radius",
                meta_json={
                    **meta_json,
                    "distance_meters": distance_meters,
                    "radius_meters": radius_meters,
                    "target_latitude": target_latitude,
                    "target_longitude": target_longitude,
                    "actual_latitude": latitude,
                    "actual_longitude": longitude,
                },
            )
        )
        self.db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You are out of area.")

    def _complete_trip(
        self,
        trip: Trip,
        odometer_km: float | None,
        attachment_meta: dict[str, str | int] | None = None,
    ) -> TripResponse:
        self._guard_trip_completable(trip)
        trip.status = TripStatus.completed
        trip.completed_at = datetime.now(UTC)
        trip.task.status = TaskStatus.completed
        self._apply_completion_odometer(trip, odometer_km)
        if attachment_meta:
            trip.completion_attachment_path = str(attachment_meta["path"])
            trip.completion_attachment_name = str(attachment_meta["name"])
            trip.completion_attachment_content_type = str(attachment_meta["content_type"])
            trip.completion_attachment_size_bytes = int(attachment_meta["size_bytes"])
        self._flag_gps_distance_deviation(trip)
        self._update_distance_deviation(trip, "Trip distance exceeded allowed deviation threshold", absolute=True)
        self.db.commit()
        self.db.refresh(trip)
        return self.serialize_trip(trip)

    @staticmethod
    def _apply_completion_odometer(trip: Trip, final_odometer_km: float | None) -> None:
        if final_odometer_km is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Final odometer reading is required")

        current_vehicle_km = trip.task.vehicle.current_kilo if trip.task.vehicle else 0
        if final_odometer_km < current_vehicle_km:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Final odometer cannot be less than the vehicle current KM",
            )

        trip.end_kilo = final_odometer_km
        trip.actual_distance_km = round(final_odometer_km - current_vehicle_km, 3)
        if trip.task.vehicle:
            trip.task.vehicle.current_kilo = final_odometer_km

    @staticmethod
    def _guard_trip_completable(trip: Trip) -> None:
        if any(stop.completed_at is None for stop in TripLifecycleService._intermediate_stops(trip)):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="All intermediate stops must be arrived before completing trip")

    def _store_completion_attachment(self, trip_id: int, attachment: UploadFile) -> dict[str, str | int]:
        return store_upload_file(
            attachment,
            local_dir=settings.trip_attachment_dir,
            stored_name_prefix=f"trip-{trip_id}",
            max_bytes=settings.max_trip_attachment_bytes,
        )

    def log_gps(self, trip_id: int, payload: GpsLogCreate, current_user: User) -> dict:
        trip = self._get_trip_for_user(trip_id, current_user)
        recorded_at = (payload.recorded_at or datetime.now(UTC)).astimezone(UTC)
        previous_log = (
            self.db.query(GpsLog)
            .filter(GpsLog.trip_id == trip.id)
            .order_by(GpsLog.recorded_at.desc(), GpsLog.id.desc())
            .first()
        )
        self.db.add(
            GpsLog(
                trip_id=trip.id,
                latitude=payload.latitude,
                longitude=payload.longitude,
                speed_kph=payload.speed_kph,
                heading=payload.heading,
                odometer_km=payload.odometer_km,
                recorded_at=recorded_at,
                point=f"SRID=4326;POINT({payload.longitude} {payload.latitude})",
            )
        )

        if payload.odometer_km is not None and trip.start_kilo is not None:
            trip.actual_distance_km = max(0, payload.odometer_km - trip.start_kilo)
        elif trip.status != TripStatus.completed:
            self._apply_gps_segment_distance(trip, previous_log, payload, recorded_at)

        self._update_distance_deviation(trip, "GPS log indicates route deviation above 10%")

        self.db.commit()
        publish_trip_location(
            trip_id=trip.id,
            latitude=payload.latitude,
            longitude=payload.longitude,
            speed_kph=payload.speed_kph,
            heading=payload.heading,
            recorded_at=recorded_at,
        )
        return {"message": "GPS log stored"}

    def _apply_gps_segment_distance(
        self,
        trip: Trip,
        previous_log: GpsLog | None,
        payload: GpsLogCreate,
        recorded_at: datetime,
    ) -> None:
        if previous_log is None:
            return

        elapsed_seconds = (recorded_at - previous_log.recorded_at.astimezone(UTC)).total_seconds()
        if elapsed_seconds <= 0:
            return

        segment_km = haversine_distance_km(previous_log.latitude, previous_log.longitude, payload.latitude, payload.longitude)
        if segment_km < 0.005:
            return

        speed_kph = segment_km / (elapsed_seconds / 3600)
        if segment_km > 5 or speed_kph > 160:
            return

        trip.actual_distance_km = round((trip.actual_distance_km or 0) + segment_km, 3)

    def _update_distance_deviation(self, trip: Trip, message: str, *, absolute: bool = False) -> None:
        if not trip.verified_distance_km:
            return

        difference_km = trip.actual_distance_km - trip.verified_distance_km
        if absolute:
            difference_km = abs(difference_km)
        else:
            difference_km = max(0, difference_km)

        trip.deviation_percent = round(
            difference_km / max(trip.verified_distance_km, 1) * 100,
            2,
        )
        if trip.deviation_percent <= 10:
            return

        if any(flag.flag_type == AuditType.route_deviation for flag in trip.audit_flags):
            return

        self.db.add(
            AuditFlag(
                trip_id=trip.id,
                flag_type=AuditType.route_deviation,
                severity="medium",
                message=message,
                meta_json={"deviation_percent": trip.deviation_percent},
            )
        )

    def _flag_gps_distance_deviation(self, trip: Trip) -> None:
        if not trip.verified_distance_km:
            return

        gps_distance_km = self._gps_tracked_distance_km(trip)
        if gps_distance_km is None:
            return

        difference_km = abs(gps_distance_km - trip.verified_distance_km)
        deviation_percent = round(difference_km / max(trip.verified_distance_km, 1) * 100, 2)
        if deviation_percent <= 10:
            return
        if any(flag.flag_type == AuditType.route_deviation for flag in trip.audit_flags):
            return

        self.db.add(
            AuditFlag(
                trip_id=trip.id,
                flag_type=AuditType.route_deviation,
                severity="medium",
                message="GPS trail distance exceeded assigned route deviation threshold",
                meta_json={
                    "gps_distance_km": gps_distance_km,
                    "planned_distance_km": trip.verified_distance_km,
                    "deviation_percent": deviation_percent,
                },
            )
        )

    @staticmethod
    def _gps_tracked_distance_km(trip: Trip) -> float | None:
        logs = sorted(trip.gps_logs, key=lambda item: item.recorded_at)
        if len(logs) < 2:
            return None

        total_distance = 0.0
        previous_log = logs[0]
        for log in logs[1:]:
            elapsed_seconds = (log.recorded_at.astimezone(UTC) - previous_log.recorded_at.astimezone(UTC)).total_seconds()
            if elapsed_seconds <= 0:
                previous_log = log
                continue

            segment_km = haversine_distance_km(previous_log.latitude, previous_log.longitude, log.latitude, log.longitude)
            speed_kph = segment_km / (elapsed_seconds / 3600)
            if 0.005 <= segment_km <= 5 and speed_kph <= 160:
                total_distance += segment_km
            previous_log = log

        return round(total_distance, 3) if total_distance else None

    @staticmethod
    def _ensure_route_summary(trip: Trip) -> bool:
        if trip.route_polyline and trip.route_polyline.get("duration_minutes"):
            return False

        total_distance = 0.0
        total_duration = 0.0
        combined_geometry: list = []
        route_points = [
            (trip.task.origin_latitude, trip.task.origin_longitude),
            *[(stop.latitude, stop.longitude) for stop in sorted(trip.task.stops, key=lambda item: item.stop_order)],
        ]

        for origin, destination in zip(route_points, route_points[1:]):
            route = get_route_summary(origin, destination)
            if not route:
                continue
            total_distance += route["distance_km"]
            total_duration += route["duration_minutes"]
            geometry = (route.get("geometry") or {}).get("coordinates") if route.get("geometry") else None
            if geometry:
                if combined_geometry:
                    combined_geometry.extend(geometry[1:])
                else:
                    combined_geometry.extend(geometry)

        if not total_distance and not total_duration and not combined_geometry:
            return False

        if total_distance:
            trip.verified_distance_km = round(total_distance, 2)
            trip.task.estimated_distance_km = round(total_distance, 2)

        route_polyline = dict(trip.route_polyline or {})
        if combined_geometry:
            route_polyline["type"] = "LineString"
            route_polyline["coordinates"] = combined_geometry
        if total_duration:
            route_polyline["duration_minutes"] = round(total_duration, 2)
        trip.route_polyline = route_polyline
        return True

    def _get_trip_for_user(self, trip_id: int, current_user: User) -> Trip:
        trip = (
            self.db.query(Trip)
            .options(
                joinedload(Trip.task).joinedload(Task.driver).joinedload(DriverProfile.user),
                joinedload(Trip.task).joinedload(Task.vehicle),
                joinedload(Trip.task).joinedload(Task.destination_geofence),
                joinedload(Trip.task).joinedload(Task.stops).joinedload(TaskStop.geofence),
            )
            .join(Trip.task)
            .filter(Trip.id == trip_id)
            .first()
        )
        if not trip:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
        if current_user.role == UserRole.driver:
            if not trip.task.driver or trip.task.driver.user_id != current_user.id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Trip not assigned to you")
        elif current_user.role != UserRole.admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins and assigned drivers can view this trip")
        return trip

    @staticmethod
    def _intermediate_stops(trip: Trip) -> list[TaskStop]:
        ordered_stops = sorted(trip.task.stops, key=lambda item: item.stop_order)
        return ordered_stops[:-1] if ordered_stops else []

    @staticmethod
    def _final_stop(trip: Trip) -> TaskStop | None:
        ordered_stops = sorted(trip.task.stops, key=lambda item: item.stop_order)
        return ordered_stops[-1] if ordered_stops else None

    @staticmethod
    def _next_incomplete_stop(trip: Trip) -> TaskStop | None:
        for stop in TripLifecycleService._intermediate_stops(trip):
            if stop.completed_at is None:
                return stop
        return None

    @staticmethod
    def _current_stop(trip: Trip) -> TaskStop | None:
        for stop in sorted(trip.task.stops, key=lambda item: item.stop_order):
            if stop.stop_order == trip.current_stop_order:
                return stop
        return trip.task.stops[-1] if trip.task.stops else None

    @staticmethod
    def serialize_trip(trip: Trip) -> TripResponse:
        return TripResponse(
            id=trip.id,
            task_id=trip.task_id,
            scheduled_at=trip.task.scheduled_at,
            driver_name=trip.task.driver.user.full_name if trip.task.driver and trip.task.driver.user else None,
            vehicle_plate=trip.task.vehicle.license_plate if trip.task.vehicle else None,
            started_at=trip.started_at,
            arrived_at=trip.arrived_at,
            completed_at=trip.completed_at,
            start_kilo=trip.start_kilo,
            end_kilo=trip.end_kilo,
            actual_distance_km=trip.actual_distance_km,
            verified_distance_km=trip.verified_distance_km,
            deviation_percent=trip.deviation_percent,
            status=trip.status,
            route_polyline=trip.route_polyline,
            current_stop_order=trip.current_stop_order,
            total_stops=trip.total_stops,
            completion_attachment_name=trip.completion_attachment_name,
            completion_attachment_content_type=trip.completion_attachment_content_type,
            completion_attachment_size_bytes=trip.completion_attachment_size_bytes,
        )

    @classmethod
    def serialize_trip_detail(cls, trip: Trip) -> TripDetailResponse:
        gps_points = [
            GpsPointResponse(
                latitude=log.latitude,
                longitude=log.longitude,
                speed_kph=log.speed_kph,
                heading=log.heading,
                recorded_at=log.recorded_at,
            )
            for log in sorted(trip.gps_logs, key=lambda item: item.recorded_at)
        ]
        latest_location = gps_points[-1] if gps_points else None
        return TripDetailResponse(
            **cls.serialize_trip(trip).model_dump(),
            task_title=trip.task.title,
            origin_name=trip.task.origin_name,
            destination_name=trip.task.destination_name,
            stops=[
                TripStopResponse(
                    id=stop.id,
                    stop_order=stop.stop_order,
                    name=stop.name,
                    latitude=stop.latitude,
                    longitude=stop.longitude,
                    completed_at=stop.completed_at,
                    actual_arrival_order=stop.actual_arrival_order,
                )
                for stop in sorted(trip.task.stops, key=lambda item: item.stop_order)
            ],
            gps_points=gps_points,
            latest_location=latest_location,
        )
