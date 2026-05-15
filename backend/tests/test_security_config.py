from io import BytesIO

import pytest
from fastapi import HTTPException, UploadFile

from app.core.config import Settings
from app.core.upload import validate_upload_file
from app.seed import seed_initial_data


def test_production_settings_reject_default_secret():
    with pytest.raises(ValueError):
        Settings(
            environment="production",
            seed_data_on_startup=False,
            cors_origins="https://vms.example.com",
            cors_origin_regex="",
        )


def test_production_settings_accept_hardened_values():
    settings = Settings(
        environment="production",
        secret_key="test-secret-that-is-not-the-default",
        seed_data_on_startup=False,
        allow_public_registration=False,
        cors_origins="https://vms.example.com",
        cors_origin_regex="",
        storage_backend="local",
    )

    assert settings.environment == "production"
    assert settings.cors_origin_list == ["https://vms.example.com"]


def test_upload_validation_rejects_disallowed_extensions():
    upload = UploadFile(filename="payload.exe", file=BytesIO(b"data"))

    with pytest.raises(HTTPException) as exc:
        validate_upload_file(upload, max_bytes=1024)

    assert exc.value.status_code == 400


def test_seed_initial_data_respects_disabled_toggle(monkeypatch):
    class BlockingSession:
        def query(self, *_args, **_kwargs):
            raise AssertionError("seed should not query the database when disabled")

    monkeypatch.setattr("app.seed.settings.seed_data_on_startup", False)

    seed_initial_data(BlockingSession())
