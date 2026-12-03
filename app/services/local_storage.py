from pathlib import Path

from app.services.storage import StorageInterface


class LocalStorage(StorageInterface):
    """Store and retrieve images using the local filesystem."""

    ALLOWED_EXTENSIONS = {".jpg", ".png", ".webp"}

    def __init__(self, upload_dir: str = "data/uploads"):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        image_id: str,
        content: bytes,
        extension: str,
    ) -> str:
        """Save an image locally and return its image ID."""

        if not image_id or not image_id.isalnum():
            raise ValueError("Invalid image ID")

        extension = extension.lower()

        if extension not in self.ALLOWED_EXTENSIONS:
            raise ValueError("Unsupported image extension")

        if not isinstance(content, bytes):
            raise TypeError("Image content must be bytes")

        destination = self.upload_dir / f"{image_id}{extension}"

        destination.write_bytes(content)

        return image_id

    def get(self, image_id: str) -> bytes:
        """Retrieve an image using its ID."""

        if not image_id or not image_id.isalnum():
            raise ValueError("Invalid image ID")

        for extension in self.ALLOWED_EXTENSIONS:
            image_path = self.upload_dir / f"{image_id}{extension}"

            if image_path.is_file():
                return image_path.read_bytes()

        raise FileNotFoundError(
            f"Image with ID '{image_id}' was not found"
        )