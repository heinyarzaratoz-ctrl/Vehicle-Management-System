from __future__ import annotations

import io
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings
from app.core.upload import validate_upload_file


def _read_upload(upload: UploadFile, *, max_bytes: int) -> tuple[io.BytesIO, int]:
    buffer = io.BytesIO()
    size_bytes = 0
    upload.file.seek(0)
    while chunk := upload.file.read(1024 * 1024):
        size_bytes += len(chunk)
        if size_bytes > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Attachment size must not exceed {max_bytes // (1024 * 1024)} MB",
            )
        buffer.write(chunk)
    buffer.seek(0)
    return buffer, size_bytes


def _store_local(buffer: io.BytesIO, *, local_dir: str, stored_name: str) -> str:
    directory = Path(local_dir)
    if not directory.is_absolute():
        directory = Path.cwd() / directory
    directory.mkdir(parents=True, exist_ok=True)

    destination = directory / stored_name
    with destination.open("wb") as output:
        output.write(buffer.read())
    return str(destination)


def _store_cloudinary(buffer: io.BytesIO, *, public_id: str) -> str:
    import cloudinary
    import cloudinary.uploader

    cloudinary.config(
        cloud_name=settings.cloudinary_cloud_name,
        api_key=settings.cloudinary_api_key,
        api_secret=settings.cloudinary_api_secret,
        secure=True,
    )
    result = cloudinary.uploader.upload(
        buffer,
        folder="vms",
        public_id=public_id,
        resource_type="auto",
        overwrite=False,
    )
    return str(result["secure_url"])


def store_upload_file(
    upload: UploadFile,
    *,
    local_dir: str,
    stored_name_prefix: str,
    max_bytes: int,
    required: bool = True,
) -> dict[str, str | int]:
    safe_name = validate_upload_file(upload, max_bytes=max_bytes, required=required)
    buffer, size_bytes = _read_upload(upload, max_bytes=max_bytes)
    suffix = Path(safe_name).suffix
    storage_key = f"{stored_name_prefix}-{uuid.uuid4().hex}"
    stored_name = f"{storage_key}{suffix}"

    if settings.storage_backend.lower() == "cloudinary":
        path = _store_cloudinary(buffer, public_id=storage_key)
    else:
        path = _store_local(buffer, local_dir=local_dir, stored_name=stored_name)

    return {
        "path": path,
        "name": safe_name,
        "content_type": upload.content_type or "application/octet-stream",
        "size_bytes": size_bytes,
    }
