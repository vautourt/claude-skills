from pydantic import BaseModel, Field
from typing import Literal, Optional
from enum import Enum


class Condition(str, Enum):
    new = "New"
    like_new = "Like New"
    good = "Good"
    fair = "Fair"
    poor = "Poor"


class Platform(str, Enum):
    ebay = "ebay"
    facebook = "facebook"
    mercari = "mercari"


class ListingCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=80)
    description: str = Field(..., min_length=1)
    price: float = Field(..., gt=0)
    condition: Condition
    category: str
    platforms: list[Platform] = Field(..., min_length=1)
    # image paths are added server-side after upload


class PostStatus(BaseModel):
    platform: Platform
    status: Literal["pending", "success", "failed"]
    platform_url: Optional[str] = None
    error: Optional[str] = None


class ListingOut(BaseModel):
    id: int
    title: str
    description: str
    price: float
    condition: str
    category: str
    images: list[str]
    created_at: str
    posts: list[PostStatus] = []
