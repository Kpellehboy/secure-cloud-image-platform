
import os
from pathlib import Path
from uuid import uuid4

from app.services.s3_storage import S3Storage


def main():
    bucket = os.getenv("S3_BUCKET")
    region = os.getenv("AWS_REGION", "us-east-1")

    if not bucket:
        raise RuntimeError("S3_BUCKET environment variable is missing")

    upload_dir = Path("data/uploads")

    image_files = [
        path for path in upload_dir.iterdir()
        if path.is_file() and path.suffix.lower() in {".jpg", ".png", ".webp"}
    ]

    if not image_files:
        raise FileNotFoundError("No local image found in data/uploads")

    image_path = max(
        image_files,
        key=lambda path: path.stat().st_mtime,
    )

    content = image_path.read_bytes()
    image_id = uuid4().hex

    storage = S3Storage(
        bucket_name=bucket,
        region_name=region,
    )

    # 1. Upload to the real S3 bucket.
    storage_id = storage.save(
        image_id=image_id,
        content=content,
        extension=image_path.suffix,
    )

    print("S3 upload successful")
    print("Storage ID:", storage_id)

    # 2. Retrieve the uploaded image.
    retrieved_content = storage.get(image_id)

    print("S3 retrieval successful")

    # 3. Compare original and retrieved bytes.
    assert retrieved_content == content

    print("Image integrity check: PASSED")

    # 4. Verify encryption metadata.
    metadata = storage.s3.head_object(
        Bucket=bucket,
        Key=f"images/{image_id}",
    )

    assert metadata.get("ServerSideEncryption") == "AES256"

    print("S3 encryption verification: PASSED")
    print("Uploaded bytes:", len(content))
    print("Encryption:", metadata["ServerSideEncryption"])


if __name__ == "__main__":
    main()
