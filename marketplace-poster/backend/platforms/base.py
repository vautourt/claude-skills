from abc import ABC, abstractmethod
from typing import Optional


class BasePlatform(ABC):
    """Abstract adapter that every marketplace must implement."""

    @abstractmethod
    async def post(
        self,
        *,
        title: str,
        description: str,
        price: float,
        condition: str,
        category: str,
        image_paths: list[str],
    ) -> dict:
        """
        Post the listing to the platform.

        Returns a dict with:
            status: "success" | "failed"
            platform_id: str | None   (the ID assigned by the platform)
            url: str | None           (direct URL to the live listing)
        """
        ...
