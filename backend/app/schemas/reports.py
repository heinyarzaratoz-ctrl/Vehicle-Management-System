from pydantic import BaseModel


class DashboardMetrics(BaseModel):
    active_trips: int
    pending_tasks: int
    total_vehicles: int
    unresolved_alerts: int


class DriverPerformance(BaseModel):
    driver_name: str
    total_trips: int
    completed_trips: int
    avg_deviation_percent: float


class MileageReportItem(BaseModel):
    trip_id: int
    task_title: str
    driver_name: str
    vehicle_plate: str
    verified_distance_km: float
