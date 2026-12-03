
from fastapi.responses import Response
from io import BytesIO
from uuid import uuid4
import warnings

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.config import STORAGE_BACKEND, create_storage


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

app = FastAPI(
    title="Secure Cloud Image Platform",
    description="Cloud-based secure image processing service",
    version="0.1.0",
)

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

ALLOWED_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
}
IMAGE_MEDIA_TYPES = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}

# Initialize the storage provider.
# LocalStorage creates data/uploads automatically.
storage = create_storage()

# Protect against excessively large decompressed images.
Image.MAX_IMAGE_PIXELS = 20_000_000

warnings.simplefilter(
    "error",
    Image.DecompressionBombWarning,
)


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "secure-cloud-image-platform",
        "version": "0.1.0",
    }


# --------------------------------------------------
# IMAGE UPLOAD ENDPOINT
# --------------------------------------------------

@app.post(
    "/api/v1/images",
    status_code=status.HTTP_201_CREATED,
)
async def upload_image(file: UploadFile = File(...)):

    # 1. Validate filename
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required",
        )

    # 2. Read file with upload size restriction
    try:
        content = await file.read(MAX_FILE_SIZE + 1)
    finally:
        await file.close()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty file",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum upload size is 5 MB",
        )

    # 3. Validate image structure and decode image
    try:
        # First pass: identify format and verify structure.
        with Image.open(BytesIO(content)) as image:
            image_format = image.format

            if image_format not in ALLOWED_FORMATS:
                raise HTTPException(
                    status_code=415,
                    detail="Unsupported image format",
                )

            image.verify()

        # Second pass: force complete image decoding.
        with Image.open(BytesIO(content)) as image:
            if image.format != image_format:
                raise ValueError("Image format mismatch")

            image.load()

    except HTTPException:
        raise

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted image",
        )

    # 4. Generate a unique image ID
    image_id = uuid4().hex
    extension = ALLOWED_FORMATS[image_format]

    # 5. Save through the storage abstraction
    try:
        storage_id = storage.save(
            image_id=image_id,
            content=content,
            extension=extension,
        )
    except OSError:
        raise HTTPException(
            status_code=500,
            detail="Image storage failed",
        )

    filename = f"{image_id}{extension}"

    # 6. Return API response
    return {
        "id": image_id,
        "storage_id": storage_id,
        "filename": filename,
        "format": image_format,
        "size_bytes": len(content),
        "storage": STORAGE_BACKEND,
        "message": "Image uploaded successfully",
    }



# --------------------------------------------------
# IMAGE RETRIEVAL ENDPOINT
# --------------------------------------------------

@app.get(
    "/api/v1/images/{image_id}",
    response_class=Response,
    responses={
        200: {
            "description": "Image retrieved successfully",
            "content": {
                "image/jpeg": {
                    "schema": {
                        "type": "string",
                        "format": "binary",
                    }
                },
                "image/png": {
                    "schema": {
                        "type": "string",
                        "format": "binary",
                    }
                },
                "image/webp": {
                    "schema": {
                        "type": "string",
                        "format": "binary",
                    }
                },
            },
        },
        400: {
            "description": "Invalid image ID",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Invalid image ID"
                    }
                }
            },
        },
        404: {
            "description": "Image not found",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Image not found"
                    }
                }
            },
        },
        500: {
            "description": "Stored image is invalid, corrupted, or unsupported",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Stored image is invalid or corrupted"
                    }
                }
            },
        },
    },
)
def get_image(image_id: str):

    # 1. Validate image ID
    if not image_id or not image_id.isalnum():
        raise HTTPException(
            status_code=400,
            detail="Invalid image ID",
        )

    # 2. Retrieve image through the storage abstraction
    try:
        content = storage.get(image_id)

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Image not found",
        )

    # 3. Identify and validate the stored image
    try:
        with Image.open(BytesIO(content)) as image:

            image_format = image.format

            if image_format not in IMAGE_MEDIA_TYPES:
                raise HTTPException(
                    status_code=500,
                    detail="Stored image has an unsupported format",
                )

            # Force complete image decoding.
            image.load()

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise HTTPException(
            status_code=500,
            detail="Stored image is invalid or corrupted",
        )

    # 4. Determine response content type and extension
    media_type = IMAGE_MEDIA_TYPES[image_format]
    extension = ALLOWED_FORMATS[image_format]

    # 5. Return the original image bytes
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": (
                f'inline; filename="{image_id}{extension}"'
            ),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )



