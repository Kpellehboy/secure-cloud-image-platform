
import boto3
from botocore.exceptions import ClientError
from app.services.storage import StorageInterface


class S3Storage(StorageInterface):
    """Store and retrieve images using Amazon S3."""

    ALLOWED_EXTENSIONS = {
        ".jpg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }

    def __init__(
        self,
        bucket_name: str,
        region_name: str | None = None,
    ):
        if not bucket_name:
            raise ValueError("S3 bucket name is required")

        self.bucket_name = bucket_name

        # Uses the AWS credential provider chain.
        # Do not hardcode AWS access keys here.
        self.s3 = boto3.client(
            "s3",
            region_name=region_name,
        )

    def save(
        self,
        image_id: str,
        content: bytes,
        extension: str,
    ) -> str:
        """Upload an image to S3 and return its storage ID."""

        if not image_id or not image_id.isalnum():
            raise ValueError("Invalid image ID")

        extension = extension.lower()

        if extension not in self.ALLOWED_EXTENSIONS:
            raise ValueError("Unsupported image extension")

        if not isinstance(content, bytes):
            raise TypeError("Image content must be bytes")

        object_key = f"images/{image_id}"

        self.s3.put_object(
            Bucket=self.bucket_name,
            Key=object_key,
            Body=content,
            ContentType=self.ALLOWED_EXTENSIONS[extension],
        )

        return image_id

    
    def get(self, image_id: str) -> bytes:
        """Download an image from S3 using its ID."""

        if not image_id or not image_id.isalnum():
            raise ValueError("Invalid image ID")

        object_key = f"images/{image_id}"

        try:
            response = self.s3.get_object(
                Bucket=self.bucket_name,
                Key=object_key,
            )

            return response["Body"].read()

        except ClientError as exc:
            error_code = exc.response.get(
                "Error", {}
            ).get("Code")

            if error_code in {"NoSuchKey", "404", "NotFound"}:
                raise FileNotFoundError(
                    f"Image '{image_id}' was not found"
                ) from exc

            raise

