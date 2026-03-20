from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class SubscriptionCreate(BaseModel):
    plan_id: int
    overage_enabled: bool = False


class SubscriptionOut(BaseModel):
    id: int
    organization_id: int
    plan_id: int
    status: str
    current_period_start: datetime
    current_period_end: datetime
    trial_ends_at: datetime | None
    canceled_at: datetime | None
    overage_enabled: bool
    external_ref: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SubscriptionWithPlanOut(BaseModel):
    """Suscripción enriquecida con datos básicos del plan."""

    id: int
    organization_id: int
    plan_id: int
    status: str
    current_period_start: datetime
    current_period_end: datetime
    trial_ends_at: datetime | None
    canceled_at: datetime | None
    overage_enabled: bool
    external_ref: str | None
    created_at: datetime
    updated_at: datetime
    # Datos del plan
    plan_name: str | None = None
    plan_slug: str | None = None
    plan_display_name: str | None = None
    plan_price: Decimal | None = None
    plan_currency: str | None = None
    plan_billing_cycle: str | None = None

    model_config = {"from_attributes": True}


class UsageOut(BaseModel):
    """Consumo de un feature en el ciclo activo."""

    feature_id: int
    feature_key: str
    feature_name: str
    feature_display_name: str | None
    unit: str | None
    quantity: Decimal
    limit_value: str
    period_start: datetime
    period_end: datetime

    model_config = {"from_attributes": True}
