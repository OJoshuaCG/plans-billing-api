from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class PlanCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    slug: str = Field(..., min_length=1, max_length=50, pattern=r"^[a-z0-9-]+$")
    display_name: str | None = Field(None, max_length=150)
    description: str | None = None
    tagline: str | None = Field(None, max_length=255)
    billing_cycle: str = Field("monthly", pattern=r"^(monthly|yearly|one_time)$")
    price: Decimal = Field(..., ge=0)
    currency: str = Field("USD", min_length=3, max_length=3)
    is_public: bool = True
    is_featured: bool = False
    color: str | None = Field(None, max_length=7)
    sort_order: int = 0
    trial_days: int = Field(0, ge=0)
    metadata: dict[str, Any] | None = None


class PlanUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    display_name: str | None = Field(None, max_length=150)
    description: str | None = None
    tagline: str | None = Field(None, max_length=255)
    billing_cycle: str | None = Field(None, pattern=r"^(monthly|yearly|one_time)$")
    price: Decimal | None = Field(None, ge=0)
    currency: str | None = Field(None, min_length=3, max_length=3)
    is_active: bool | None = None
    is_public: bool | None = None
    is_featured: bool | None = None
    color: str | None = Field(None, max_length=7)
    sort_order: int | None = None
    trial_days: int | None = Field(None, ge=0)
    metadata: dict[str, Any] | None = None


class PlanOut(BaseModel):
    id: int
    name: str
    slug: str
    display_name: str | None
    description: str | None
    tagline: str | None
    billing_cycle: str
    price: Decimal
    currency: str
    is_active: bool
    is_public: bool
    is_featured: bool
    color: str | None
    sort_order: int
    trial_days: int
    metadata: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PlanFeatureAssign(BaseModel):
    feature_id: int
    limit_value: str = Field(..., max_length=50)
    display_value: str | None = Field(None, max_length=100)
    is_enabled: bool = True
    sort_order: int = 0


class PlanFeatureUpdate(BaseModel):
    limit_value: str | None = Field(None, max_length=50)
    display_value: str | None = Field(None, max_length=100)
    is_enabled: bool | None = None
    sort_order: int | None = None


class PlanFeatureOut(BaseModel):
    id: int
    plan_id: int
    feature_id: int
    limit_value: str
    display_value: str | None
    is_enabled: bool
    sort_order: int

    model_config = {"from_attributes": True}


class FeatureSummary(BaseModel):
    """Feature anidado en la respuesta pública de un plan."""

    id: int
    key: str
    name: str
    display_name: str | None
    category: str | None
    icon: str | None
    unit: str | None
    value_type: str
    sort_order: int
    is_highlighted: bool
    limit_value: str
    display_value: str | None
    is_enabled: bool

    model_config = {"from_attributes": True}


class PlanWithFeaturesOut(BaseModel):
    """Respuesta pública de un plan con sus features para el frontend."""

    id: int
    name: str
    slug: str
    display_name: str | None
    description: str | None
    tagline: str | None
    billing_cycle: str
    price: Decimal
    currency: str
    is_featured: bool
    color: str | None
    sort_order: int
    trial_days: int
    metadata: dict[str, Any] | None
    features: list[FeatureSummary]

    model_config = {"from_attributes": True}
