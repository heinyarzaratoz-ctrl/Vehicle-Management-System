from __future__ import annotations

from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session

from app.models.entities import DriverProfile, Task, TaskStatus, TaskStop, Trip, User, UserRole, Vehicle
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.geo import haversine_distance_km
from app.services.notifications import dispatch_push_to_user
from app.services.osrm import get_route_summary


class TaskAssignmentService:
    def __init__(self, db: Session):
        self.db = db

    def list_tasks(self, current_user: User) -> list[Task]:
        query = self.db.query(Task).order_by(Task.created_at.desc())
        if current_user.role == UserRole.driver:
            driver = self.db.query(DriverProfile).filter(DriverProfile.user_id == current_user.id).first()
            if not driver:
                return []
            query = query.filter(Task.driver_id == driver.id)
        elif current_user.role != UserRole.admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins and drivers can view tasks")
        tasks = query.all()
        changed = False
        for task in tasks:
            if task.estimated_distance_km is None:
                self._ensure_estimated_distance(task)
                changed = True
        if changed:
            self.db.commit()
        return tasks

    def create_task(self, payload: TaskCreate, current_user: User) -> Task:
        vehicle, driver = self._get_active_assignment_targets(payload.vehicle_id, payload.driver_id)

        route_points = [stop.model_dump() for stop in payload.stops]
        stops = [*route_points, self._ending_point_from_payload(payload)]
        estimated_distance, route_polyline = self._route_summary_for_stops(payload, stops)
        final_stop = self._ending_point_from_payload(payload)

        task = Task(
            **payload.model_dump(
                exclude={
                    "estimated_distance_km",
                    "stops",
                    "destination_name",
                    "destination_address",
                    "destination_latitude",
                    "destination_longitude",
                    "geofence_id",
                }
            ),
            destination_name=final_stop["name"],
            destination_address=final_stop.get("address"),
            destination_latitude=final_stop["latitude"],
            destination_longitude=final_stop["longitude"],
            geofence_id=final_stop.get("geofence_id"),
            estimated_distance_km=estimated_distance,
            created_by_id=current_user.id,
            status=TaskStatus.assigned,
        )
        self.db.add(task)
        self.db.flush()
        self._replace_task_stops(task, stops)
        self.db.add(
            Trip(
                task_id=task.id,
                verified_distance_km=estimated_distance,
                route_polyline=route_polyline,
                total_stops=len(stops),
            )
        )
        self.db.commit()
        self.db.refresh(task)

        dispatch_push_to_user(
            self.db,
            driver.user_id,
            title="New assigned trip",
            body=f"{task.title} has been assigned to you.",
            data={"task_id": str(task.id), "type": "task_assigned"},
        )
        return task

    def update_task(self, task_id: int, payload: TaskUpdate) -> Task:
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        self._guard_task_editable(task)

        _, driver = self._get_active_assignment_targets(payload.vehicle_id, payload.driver_id)

        route_points = [stop.model_dump() for stop in payload.stops]
        stops = [*route_points, self._ending_point_from_payload(payload)]
        estimated_distance, route_polyline = self._route_summary_for_stops(payload, stops)
        final_stop = self._ending_point_from_payload(payload)

        task.title = payload.title
        task.description = payload.description
        task.origin_name = payload.origin_name
        task.origin_address = payload.origin_address
        task.origin_latitude = payload.origin_latitude
        task.origin_longitude = payload.origin_longitude
        task.destination_name = final_stop["name"]
        task.destination_address = final_stop.get("address")
        task.destination_latitude = final_stop["latitude"]
        task.destination_longitude = final_stop["longitude"]
        task.geofence_id = final_stop.get("geofence_id")
        task.scheduled_at = payload.scheduled_at
        task.vehicle_id = payload.vehicle_id
        task.driver_id = payload.driver_id
        task.estimated_distance_km = estimated_distance

        task.stops.clear()
        self.db.flush()
        self._replace_task_stops(task, stops)

        if task.trip:
            task.trip.verified_distance_km = estimated_distance
            task.trip.route_polyline = route_polyline
            task.trip.total_stops = len(stops)
            task.trip.current_stop_order = 1

        self.db.commit()
        self.db.refresh(task)

        dispatch_push_to_user(
            self.db,
            driver.user_id,
            title="Trip assignment updated",
            body=f"{task.title} has been updated.",
            data={"task_id": str(task.id), "type": "task_updated"},
        )
        return task

    def delete_task(self, task_id: int) -> Response:
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        self._guard_task_editable(task)
        if task.trip:
            self.db.delete(task.trip)
            self.db.flush()
        self.db.delete(task)
        self.db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    def _get_active_assignment_targets(self, vehicle_id: int, driver_id: int) -> tuple[Vehicle, DriverProfile]:
        vehicle = self.db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.is_active.is_(True)).first()
        driver = (
            self.db.query(DriverProfile)
            .join(DriverProfile.user)
            .filter(DriverProfile.id == driver_id, User.is_active.is_(True))
            .first()
        )
        if not vehicle or not driver:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Vehicle or driver not found")
        return vehicle, driver

    @staticmethod
    def _estimated_distance_from_points(origin: tuple[float, float], stops: list[dict]) -> float | None:
        total_distance = 0.0
        previous_point = origin
        for stop in stops:
            total_distance += haversine_distance_km(previous_point[0], previous_point[1], stop["latitude"], stop["longitude"])
            previous_point = (stop["latitude"], stop["longitude"])
        return round(total_distance, 2) if total_distance else None

    @staticmethod
    def _ending_point_from_payload(payload: TaskCreate | TaskUpdate) -> dict:
        return {
            "name": payload.destination_name,
            "address": payload.destination_address,
            "latitude": payload.destination_latitude,
            "longitude": payload.destination_longitude,
            "geofence_id": payload.geofence_id,
        }

    def _route_summary_for_stops(self, payload: TaskCreate | TaskUpdate, stops: list[dict]) -> tuple[float | None, dict | None]:
        total_estimated_distance = 0.0
        total_estimated_duration = 0.0
        combined_geometry: list = []
        route = None
        previous_point = (payload.origin_latitude, payload.origin_longitude)
        for stop in stops:
            route = get_route_summary(previous_point, (stop["latitude"], stop["longitude"]))
            if route:
                total_estimated_distance += route["distance_km"]
                total_estimated_duration += route["duration_minutes"]
                geometry = (route.get("geometry") or {}).get("coordinates") if route.get("geometry") else None
                if geometry:
                    if combined_geometry:
                        combined_geometry.extend(geometry[1:])
                    else:
                        combined_geometry.extend(geometry)
            previous_point = (stop["latitude"], stop["longitude"])

        estimated_distance = payload.estimated_distance_km or (route["distance_km"] if route else None)
        if total_estimated_distance:
            estimated_distance = round(total_estimated_distance, 2)
        if estimated_distance is None:
            estimated_distance = self._estimated_distance_from_points((payload.origin_latitude, payload.origin_longitude), stops)
        route_polyline = {"type": "LineString", "coordinates": combined_geometry} if combined_geometry else (route["geometry"] if route else None)
        if route_polyline and total_estimated_duration:
            route_polyline["duration_minutes"] = round(total_estimated_duration, 2)
        return estimated_distance, route_polyline

    @staticmethod
    def _guard_task_editable(task: Task) -> None:
        if task.trip and task.trip.status != "not_started":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only trips that have not started can be edited or deleted",
            )

    def _ensure_estimated_distance(self, task: Task) -> None:
        if task.estimated_distance_km is not None:
            return
        ordered_stops = [
            {"latitude": stop.latitude, "longitude": stop.longitude}
            for stop in sorted(task.stops, key=lambda item: item.stop_order)
        ] or [{"latitude": task.destination_latitude, "longitude": task.destination_longitude}]
        task.estimated_distance_km = self._estimated_distance_from_points((task.origin_latitude, task.origin_longitude), ordered_stops)

    def _replace_task_stops(self, task: Task, stops: list[dict]) -> None:
        for index, stop in enumerate(stops, start=1):
            self.db.add(
                TaskStop(
                    task_id=task.id,
                    stop_order=index,
                    name=stop["name"],
                    address=stop.get("address"),
                    latitude=stop["latitude"],
                    longitude=stop["longitude"],
                    geofence_id=stop.get("geofence_id"),
                )
            )
