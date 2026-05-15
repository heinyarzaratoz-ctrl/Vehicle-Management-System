from time import time

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.redis_client import get_redis_client
from app.db.session import get_db

router = APIRouter(prefix="/ops", tags=["observability"])
_started_at = time()


@router.get("/ready")
def readiness(response: Response, db: Session = Depends(get_db)):
    checks = {"database": "ok", "redis": "ok"}
    try:
        db.execute(text("select 1"))
    except Exception:
        checks["database"] = "error"
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    try:
        get_redis_client().ping()
    except Exception:
        checks["redis"] = "error"

    return {"status": "ok" if checks["database"] == "ok" else "degraded", "checks": checks}


@router.get("/metrics")
def metrics():
    uptime_seconds = int(time() - _started_at)
    return Response(
        content=f"vms_app_uptime_seconds {uptime_seconds}\n",
        media_type="text/plain; version=0.0.4",
    )
