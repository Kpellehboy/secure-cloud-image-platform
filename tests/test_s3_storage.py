
from unittest.mock import Mock

import pytest

from app.services.s3_storage import S3Storage


def test_s3_save_uploads_object(monkeypatch):
    mock_client = Mock()

    monkeypatch.setattr(
        "app.services.s3_storage.boto3.client",
        lambda *args, **kwargs: mock_client,
    )

    storage = S3Storage(
        bucket_name="test-bucket",
        region_name="us-east-1",
    )

    result = storage.save(
        image_id="testimage123",
        content=b"sample-png-content",
        extension=".png",
    )

    assert result == "testimage123"

    mock_client.put_object.assert_called_once_with(
        Bucket="test-bucket",
        Key="images/testimage123",
        Body=b"sample-png-content",
        ContentType="image/png",
    )


def test_s3_get_retrieves_object(monkeypatch):
    mock_client = Mock()

    mock_body = Mock()
    mock_body.read.return_value = b"sample-image-content"

    mock_client.get_object.return_value = {
        "Body": mock_body
    }

    monkeypatch.setattr(
        "app.services.s3_storage.boto3.client",
        lambda *args, **kwargs: mock_client,
    )

    storage = S3Storage(
        bucket_name="test-bucket",
        region_name="us-east-1",
    )

    result = storage.get("testimage123")

    assert result == b"sample-image-content"

    mock_client.get_object.assert_called_once_with(
        Bucket="test-bucket",
        Key="images/testimage123",
    )


def test_s3_rejects_invalid_extension(monkeypatch):
    mock_client = Mock()

    monkeypatch.setattr(
        "app.services.s3_storage.boto3.client",
        lambda *args, **kwargs: mock_client,
    )

    storage = S3Storage(bucket_name="test-bucket")

    with pytest.raises(ValueError):
        storage.save(
            image_id="testimage123",
            content=b"sample",
            extension=".pdf",
        )

    mock_client.put_object.assert_not_called()
