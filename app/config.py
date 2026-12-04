
import os

from app.services.local_storage import LocalStorage
from app.services.s3_storage import S3Storage


# Storage configuration
STORAGE_BACKEND = os.getenv(
    "STORAGE_BACKEND",
    "local",
).strip().lower()

# AWS configuration
AWS_REGION = (
    os.getenv("AWS_REGION")
    or os.getenv("AWS_DEFAULT_REGION")
    or "us-east-1"
).strip()

# S3 configuration
S3_BUCKET = os.getenv("S3_BUCKET", "").strip()


def create_storage():
    """Create the configured storage provider."""

    if STORAGE_BACKEND == "local":
        return LocalStorage()

    if STORAGE_BACKEND == "s3":
        if not S3_BUCKET:
            raise RuntimeError(
                "S3_BUCKET must be configured when using S3 storage"
            )

        return S3Storage(
            bucket_name=S3_BUCKET,
            region_name=AWS_REGION,
        )

    raise ValueError(
        f"Unsupported storage backend: {STORAGE_BACKEND}"
    )
