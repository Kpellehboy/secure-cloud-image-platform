
import pytest
from unittest.mock import Mock

import app.config as config
from app.services.local_storage import LocalStorage


def test_local_storage_is_default(monkeypatch):
    monkeypatch.setattr(
        config,
        "STORAGE_BACKEND",
        "local",
    )

    storage = config.create_storage()

    assert isinstance(storage, LocalStorage)


def test_s3_requires_bucket(monkeypatch):
    monkeypatch.setattr(
        config,
        "STORAGE_BACKEND",
        "s3",
    )
    monkeypatch.setattr(
        config,
        "S3_BUCKET",
        None,
    )

    with pytest.raises(RuntimeError):
        config.create_storage()


def test_s3_storage_is_selected(monkeypatch):
    mock_storage = Mock()

    monkeypatch.setattr(
        config,
        "STORAGE_BACKEND",
        "s3",
    )
    monkeypatch.setattr(
        config,
        "S3_BUCKET",
        "test-bucket",
    )
    monkeypatch.setattr(
        config,
        "AWS_REGION",
        "us-east-1",
    )
    monkeypatch.setattr(
        config,
        "S3Storage",
        lambda **kwargs: mock_storage,
    )

    storage = config.create_storage()

    assert storage is mock_storage
