from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class FeatureCreate(BaseModel):
    key: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-z0-9_]+$")
    name: str = Field(..., min_length=1, max_length=150)
    display_name: str | None = Field(None, max_length=150)
    description: str | None = None
    value_type: str = Field(
        ..., pattern=r"^(boolean|integer|decimal|unlimited|tier|qualitative)$"
    )
    unit: str | None = Field(None, max_length=30)
    icon: str | None = Field(None, max_length=50)
    category: str | None = Field(None, max_length=50)
    sort_order: int = 0
    is_highlighted: bool = False
    metadata: dict[str, Any] | None = None


class FeatureUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=150)
    display_name: str | None = Field(None, max_length=150)
    description: str | None = None
    unit: str | None = Field(None, max_length=30)
    icon: str | None = Field(None, max_length=50)
    category: str | None = Field(None, max_length=50)
    sort_order: int | None = None
    is_highlighted: bool | None = None
    is_active: bool | None = None
    metadata: dict[str, Any] | None = None


class FeatureOut(BaseModel):
    id: int
    key: str
    name: str
    display_name: str | None
    description: str | None
    value_type: str
    unit: str | None
    icon: str | None
    category: str | None
    sort_order: int
    is_highlighted: bool
    is_active: bool
    metadata: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
