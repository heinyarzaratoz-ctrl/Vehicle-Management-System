from fastapi import FastAPI

from app.routers import auth, lookups, master, observability, reports, tasks, trips, vehicle_requests, ws


def register_routes(app: FastAPI) -> None:
    api_routers = (
        auth.router,
        lookups.router,
        master.router,
        tasks.router,
        trips.router,
        vehicle_requests.router,
        reports.router,
        observability.router,
    )

    for api_router in api_routers:
        app.include_router(api_router, prefix="/api", include_in_schema=False)
        app.include_router(api_router, prefix="/api/v1")

    app.include_router(ws.router, prefix="/ws")
    app.include_router(ws.router, prefix="/api/v1/ws")
