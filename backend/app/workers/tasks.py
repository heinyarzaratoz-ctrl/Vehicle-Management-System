from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.services.fcm import send_push_to_user


@celery_app.task(name="vms.healthcheck")
def healthcheck() -> dict[str, str]:
    """Verifies that Celery workers can receive and execute VMS tasks."""
    return {"status": "ok"}


@celery_app.task(name="vms.reports.generate_dashboard_snapshot")
def generate_dashboard_snapshot() -> dict[str, str]:
    """
    Placeholder for scheduled report snapshots.

    Enterprise reports should run in workers so API requests stay responsive
    and long-running exports can be retried independently.
    """
    return {"status": "queued"}


@celery_app.task(
    name="vms.notifications.send_push_to_user",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5,
)
def send_push_notification(user_id: int, title: str, body: str, data: dict[str, str] | None = None) -> dict[str, str]:
    """Delivers push notifications through a retryable worker boundary."""
    with SessionLocal() as db:
        send_push_to_user(db, user_id, title=title, body=body, data=data)
    return {"status": "sent"}
