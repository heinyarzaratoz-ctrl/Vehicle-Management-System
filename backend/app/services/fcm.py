import json
import logging
from pathlib import Path

import requests
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2 import service_account
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import UserDeviceToken

logger = logging.getLogger(__name__)

_cached_project_id: str | None = None
_cached_credentials = None


def _service_account_path() -> Path | None:
    if settings.firebase_service_account_path:
        return Path(settings.firebase_service_account_path)
    candidate = Path(__file__).resolve().parents[2] / "firebase-service-account.json"
    return candidate if candidate.exists() else None


def _load_credentials():
    global _cached_credentials, _cached_project_id
    service_path = _service_account_path()
    if not service_path or not service_path.exists():
        return None, None

    if _cached_credentials is None:
        credentials = service_account.Credentials.from_service_account_file(
            str(service_path),
            scopes=["https://www.googleapis.com/auth/firebase.messaging"],
        )
        _cached_credentials = credentials
        with service_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
        _cached_project_id = payload.get("project_id")

    credentials = _cached_credentials
    if not credentials.valid:
        credentials.refresh(GoogleAuthRequest())
    return credentials, _cached_project_id


def send_push_to_user(
    db: Session,
    user_id: int,
    *,
    title: str,
    body: str,
    data: dict[str, str] | None = None,
) -> None:
    credentials, project_id = _load_credentials()
    if not credentials or not project_id:
        logger.warning("Skipping FCM push because Firebase service account credentials are not configured.")
        return

    tokens = (
        db.query(UserDeviceToken)
        .filter(UserDeviceToken.user_id == user_id, UserDeviceToken.is_active.is_(True))
        .all()
    )
    if not tokens:
        logger.info("Skipping FCM push because user_id=%s has no active device tokens.", user_id)
        return

    url = f"https://fcm.googleapis.com/v1/projects/{project_id}/messages:send"
    headers = {
        "Authorization": f"Bearer {credentials.token}",
        "Content-Type": "application/json; charset=UTF-8",
    }

    deactivated_tokens = False
    for device_token in tokens:
        payload = {
            "message": {
                "token": device_token.token,
                "data": {
                    **(data or {}),
                    "title": title,
                    "body": body,
                },
                "android": {
                    "priority": "high",
                },
            }
        }
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=15)
            if response.status_code >= 400:
                logger.warning(
                    "FCM push failed for user_id=%s status=%s response=%s",
                    user_id,
                    response.status_code,
                    response.text,
                )
                if response.status_code in {404, 410} or "UNREGISTERED" in response.text:
                    device_token.is_active = False
                    deactivated_tokens = True
        except requests.RequestException:
            logger.exception("FCM push request failed for user_id=%s.", user_id)
            continue

    if deactivated_tokens:
        db.commit()
