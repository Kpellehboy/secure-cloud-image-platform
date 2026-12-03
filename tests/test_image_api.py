
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

import app.main as main
from app.services.local_storage import LocalStorage


# --------------------------------------------------
# TEST HELPERS
# --------------------------------------------------

def create_test_image(image_format="PNG"):
    """Generate a valid test image in memory."""

    buffer = io.BytesIO()

    image = Image.new(
        "RGB",
        (32, 32),
        color=(50, 120, 200),
    )

    image.save(buffer, format=image_format)

    return buffer.getvalue()


# --------------------------------------------------
# TEST FIXTURES
# --------------------------------------------------

@pytest.fixture
def test_storage(tmp_path, monkeypatch):
    """
    Replace the application's storage provider with
    isolated local storage for each test.
    """

    storage = LocalStorage(
        upload_dir=str(tmp_path)
    )

    monkeypatch.setattr(
        main,
        "storage",
        storage,
    )

    monkeypatch.setattr(
        main,
        "STORAGE_BACKEND",
        "local",
    )

    return storage


@pytest.fixture
def client(test_storage):
    """Create a FastAPI test client."""

    return TestClient(main.app)


# --------------------------------------------------
# HEALTH CHECK TEST
# --------------------------------------------------

def test_health_check(client):

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["service"] == "secure-cloud-image-platform"


# --------------------------------------------------
# IMAGE UPLOAD TESTS
# --------------------------------------------------

def test_upload_valid_png(client, test_storage):

    image_content = create_test_image("PNG")

    response = client.post(
        "/api/v1/images",
        files={
            "file": (
                "sample.png",
                image_content,
                "image/png",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"]
    assert data["storage"] == "local"
    assert data["format"] == "PNG"
    assert data["size_bytes"] == len(image_content)

    # Confirm that the image was physically saved.
    saved_image = (
        test_storage.upload_dir
        / data["filename"]
    )

    assert saved_image.is_file()
    assert saved_image.read_bytes() == image_content


def test_upload_rejects_empty_file(client):

    response = client.post(
        "/api/v1/images",
        files={
            "file": (
                "empty.png",
                b"",
                "image/png",
            )
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Empty file"


def test_upload_rejects_unsupported_format(client):

    gif_content = create_test_image("GIF")

    response = client.post(
        "/api/v1/images",
        files={
            "file": (
                "sample.gif",
                gif_content,
                "image/gif",
            )
        },
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "Unsupported image format"


def test_upload_rejects_corrupted_image(client):

    corrupted_content = b"\xff\xd8broken image"

    response = client.post(
        "/api/v1/images",
        files={
            "file": (
                "corrupted.jpg",
                corrupted_content,
                "image/jpeg",
            )
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid or corrupted image"


def test_upload_rejects_oversized_file(client):

    oversized_content = (
        b"x" * (main.MAX_FILE_SIZE + 1)
    )

    response = client.post(
        "/api/v1/images",
        files={
            "file": (
                "oversized.png",
                oversized_content,
                "image/png",
            )
        },
    )

    assert response.status_code == 413
    assert response.json()["detail"] == (
        "Maximum upload size is 5 MB"
    )


# --------------------------------------------------
# IMAGE RETRIEVAL TESTS
# --------------------------------------------------

def test_retrieve_existing_png(client, test_storage):

    image_id = "testimage123"

    image_content = create_test_image("PNG")

    # Prepare an existing image in temporary storage.
    test_storage.save(
        image_id=image_id,
        content=image_content,
        extension=".png",
    )

    response = client.get(
        f"/api/v1/images/{image_id}"
    )

    assert response.status_code == 200

    # Verify the original image bytes.
    assert response.content == image_content

    # Verify HTTP response headers.
    assert response.headers["content-type"] == "image/png"

    assert response.headers["content-disposition"] == (
        f'inline; filename="{image_id}.png"'
    )

    assert response.headers["x-content-type-options"] == "nosniff"

    assert response.headers["cache-control"] == "private, no-store"


def test_retrieve_existing_jpeg(client, test_storage):

    image_id = "testjpeg123"

    image_content = create_test_image("JPEG")

    test_storage.save(
        image_id=image_id,
        content=image_content,
        extension=".jpg",
    )

    response = client.get(
        f"/api/v1/images/{image_id}"
    )

    assert response.status_code == 200
    assert response.content == image_content
    assert response.headers["content-type"] == "image/jpeg"


def test_retrieve_nonexistent_image(client):

    response = client.get(
        "/api/v1/images/nonexistentimage123"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Image not found"
    }


def test_retrieve_image_with_invalid_id(client):

    response = client.get(
        "/api/v1/images/invalid-image-id!"
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": "Invalid image ID"
    }
