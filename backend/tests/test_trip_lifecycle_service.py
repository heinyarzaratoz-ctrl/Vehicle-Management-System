from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.services.trip_lifecycle_service import TripLifecycleService


def test_completion_odometer_updates_actual_km_and_vehicle_current_km():
    vehicle = SimpleNamespace(current_kilo=1250.5)
    trip = SimpleNamespace(task=SimpleNamespace(vehicle=vehicle))

    TripLifecycleService._apply_completion_odometer(trip, 1281.75)

    assert trip.end_kilo == 1281.75
    assert trip.actual_distance_km == 31.25
    assert vehicle.current_kilo == 1281.75


def test_completion_odometer_rejects_final_reading_below_vehicle_current_km():
    vehicle = SimpleNamespace(current_kilo=1250.5)
    trip = SimpleNamespace(task=SimpleNamespace(vehicle=vehicle))

    with pytest.raises(HTTPException) as exc:
        TripLifecycleService._apply_completion_odometer(trip, 1249)

    assert exc.value.status_code == 400
    assert vehicle.current_kilo == 1250.5


def test_radius_guard_allows_point_inside_geofence_radius():
    db = SimpleNamespace(add=lambda item: None, commit=lambda: None)
    service = TripLifecycleService(db)
    trip = SimpleNamespace(id=1)

    service._guard_point_inside_radius(
        trip,
        latitude=17.00181963935574,
        longitude=96.1466372919497,
        target_latitude=17.00181963935574,
        target_longitude=96.1466372919497,
        radius_meters=100,
        message_prefix="Trip completion attempted",
        meta_json={"validation_target": "destination_geofence"},
    )


def test_radius_guard_rejects_point_outside_geofence_radius():
    added = []
    db = SimpleNamespace(add=added.append, commit=lambda: None)
    service = TripLifecycleService(db)
    trip = SimpleNamespace(id=1)

    with pytest.raises(HTTPException) as exc:
        service._guard_point_inside_radius(
            trip,
            latitude=16.8661,
            longitude=96.1951,
            target_latitude=17.00181963935574,
            target_longitude=96.1466372919497,
            radius_meters=100,
            message_prefix="Trip completion attempted",
            meta_json={"validation_target": "destination_geofence"},
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == "You are out of area."
    assert added[0].meta_json["validation_target"] == "destination_geofence"
