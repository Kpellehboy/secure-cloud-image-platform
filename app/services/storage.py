
from abc import ABC, abstractmethod


class StorageInterface(ABC):

    @abstractmethod
    def save(
        self,
        image_id: str,
        content: bytes,
        extension: str,
    ) -> str:
        """Save an image and return its storage identifier."""
        pass

    @abstractmethod
    def get(self, image_id: str) -> bytes:
        """Retrieve an image using its identifier."""
        pass
