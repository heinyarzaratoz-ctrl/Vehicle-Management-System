from typing import Any

import requests

from app.core.config import settings


def get_route_summary(origin: tuple[float, float], destination: tuple[float, float]) -> dict[str, Any] | None:
    url = (
        f"{settings.osrm_base_url}/route/v1/driving/"
        f"{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
        "?overview=full&geometries=geojson"
    )
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException:
        return None

    routes = payload.get("routes") or []
    if not routes:
        return None
    route = routes[0]
    return {
        "distance_km": round(route["distance"] / 1000, 2),
        "duration_minutes": round(route["duration"] / 60, 2),
        "geometry": route.get("geometry"),
    }
