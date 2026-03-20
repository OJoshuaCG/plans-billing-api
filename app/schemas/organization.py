from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    slug: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-z0-9-]+$")
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=30)
    country: str | None = Field(None, min_length=2, max_length=2)
    timezone: str = "UTC"
    metadata: dict[str, Any] | None = None


class OrganizationUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=30)
    country: str | None = Field(None, min_length=2, max_length=2)
    timezone: str | None = None
    is_active: bool | None = None
    metadata: dict[str, Any] | None = None


class OrganizationOut(BaseModel):
    id: int
    name: str
    slug: str
    email: str | None
    phone: str | None
    country: str | None
    timezone: str
    is_active: bool
    metadata: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrgMemberAdd(BaseModel):
    user_id: int
    role: str = Field("member", pattern=r"^(owner|admin|member)$")


class OrgMemberUpdate(BaseModel):
    role: str | None = Field(None, pattern=r"^(owner|admin|member)$")
    is_active: bool | None = None


class OrgMemberOut(BaseModel):
    id: int
    organization_id: int
    user_id: int
    role: str
    is_active: bool
    invited_by: int | None
    joined_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
