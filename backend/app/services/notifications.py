import logging

from sqlalchemy.orm import Session

from app.core.config import settings
from app.services.fcm import send_push_to_user

logger = logging.getLogger(__name__)


def dispatch_push_to_user(
    db: Session,
    user_id: int,
    *,
    title: str,
    body: str,
    data: dict[str, str] | None = None,
) -> None:
    if settings.notification_delivery_mode.lower() == "celery":
        try:
            from app.workers.tasks import send_push_notification

            send_push_notification.delay(user_id=user_id, title=title, body=body, data=data or {})
            return
        except Exception:
            logger.exception("Unable to enqueue push notification; falling back to inline delivery.")

    send_push_to_user(db, user_id, title=title, body=body, data=data)
