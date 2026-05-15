from app.main import app


def test_legacy_and_versioned_api_routes_are_mounted():
    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/api/auth/login" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/tasks" in paths
    assert "/api/v1/tasks" in paths
    assert "/api/v1/health" in paths
    assert "/api/ops/ready" in paths
    assert "/api/v1/ops/ready" in paths


def test_legacy_and_versioned_websocket_routes_are_mounted():
    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/ws/trips/{trip_id}" in paths
    assert "/api/v1/ws/trips/{trip_id}" in paths
