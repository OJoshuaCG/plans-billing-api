from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class TransactionOut(BaseModel):
    id_transaction: int
    id_order: int
    amount: Decimal
    currency: str
    status: str
    payment_method: str | None
    gateway: str | None
    external_ref: str | None
    processed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id_order: int
    organization_id: int
    plan_id: int
    type: str
    amount: Decimal
    tax: Decimal
    total: Decimal
    currency: str
    status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime
    # Datos enriquecidos del JOIN
    plan_name: str | None = None
    plan_slug: str | None = None
    organization_name: str | None = None

    model_config = {"from_attributes": True}


class OrderWithTransactionOut(BaseModel):
    id_order: int
    organization_id: int
    plan_id: int
    type: str
    amount: Decimal
    tax: Decimal
    total: Decimal
    currency: str
    status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime
    plan_name: str | None = None
    plan_slug: str | None = None
    organization_name: str | None = None
    transaction: TransactionOut | None = None

    model_config = {"from_attributes": True}
