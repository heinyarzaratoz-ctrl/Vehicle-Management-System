from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings


def validate_upload_file(upload: UploadFile, *, max_bytes: int, required: bool = True) -> str:
    if not upload or not upload.filename:
        if required:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Attachment is required")
        return "attachment"

    safe_name = Path(upload.filename).name
    extension = Path(safe_name).suffix.lower().lstrip(".")
    if extension not in settings.allowed_upload_extension_set:
        allowed = ", ".join(sorted(settings.allowed_upload_extension_set))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Attachment type not allowed. Allowed file types: {allowed}",
        )

    upload_size = getattr(upload, "size", None)
    if upload_size is not None and upload_size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Attachment size must not exceed {max_bytes // (1024 * 1024)} MB",
        )

    return safe_name
