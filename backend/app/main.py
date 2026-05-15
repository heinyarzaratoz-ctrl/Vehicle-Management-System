import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import register_routes
from app.core.config import settings
from app.core.logging import configure_logging
from app.core.rate_limit import SLOWAPI_AVAILABLE, RateLimitExceeded, SlowAPIMiddleware, limiter, rate_limit_exceeded_handler
from app.db.session import SessionLocal
from app.realtime.gps_events import relay_trip_location_events
from app.seed import seed_initial_data

configure_logging()

app = FastAPI(title=settings.app_name, debug=settings.debug)
_realtime_stop_event: asyncio.Event | None = None
_realtime_task: asyncio.Task | None = None
if SLOWAPI_AVAILABLE and limiter and RateLimitExceeded and SlowAPIMiddleware and rate_limit_exceeded_handler:
    app.state.limiter = limiter
if settings.rate_limit_enabled and SLOWAPI_AVAILABLE and RateLimitExceeded and SlowAPIMiddleware and rate_limit_exceeded_handler:
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup():
    global _realtime_stop_event, _realtime_task
    if settings.seed_data_on_startup:
        with SessionLocal() as db:
            seed_initial_data(db)
    _realtime_stop_event = asyncio.Event()
    _realtime_task = asyncio.create_task(relay_trip_location_events(_realtime_stop_event))


@app.on_event("shutdown")
async def on_shutdown():
    if _realtime_stop_event:
        _realtime_stop_event.set()
    if _realtime_task:
        _realtime_task.cancel()
        try:
            await _realtime_task
        except asyncio.CancelledError:
            pass


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/api/v1/health")
def versioned_health_check():
    return {"status": "ok"}


@app.get("/")
def root():
    return {"message": "Vehicle Management System API", "docs": "/docs", "health": "/health", "versioned_health": "/api/v1/health"}


register_routes(app)
