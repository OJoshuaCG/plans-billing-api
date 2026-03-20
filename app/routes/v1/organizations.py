from fastapi import APIRouter, Query

from app.controllers.organization_controller import OrganizationController
from app.schemas.organization import (
    OrgMemberAdd,
    OrgMemberOut,
    OrgMemberUpdate,
    OrganizationCreate,
    OrganizationOut,
    OrganizationUpdate,
)
from app.utils.pagination import PaginationDep
from app.utils.response import ApiResponse, empty, paginated, success

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get("/", response_model=ApiResponse[list[OrganizationOut]])
async def list_organizations(
    pagination: PaginationDep,
    is_active: bool | None = Query(None, description="Filtrar por estado activo"),
):
    controller = OrganizationController()
    orgs = controller.list_organizations(
        is_active=is_active,
        limit=pagination.size,
        offset=pagination.offset,
    )
    total = controller.count_organizations(is_active=is_active)
    return paginated(orgs, total=total, pagination=pagination)


@router.post("/", response_model=ApiResponse[OrganizationOut], status_code=201)
async def create_organization(body: OrganizationCreate):
    org = OrganizationController().create_organization(body.model_dump())
    return success(data=org, message="Organización creada exitosamente")


@router.get("/{org_id}", response_model=ApiResponse[OrganizationOut])
async def get_organization(org_id: int):
    return success(data=OrganizationController().get_organization(org_id))


@router.put("/{org_id}", response_model=ApiResponse[OrganizationOut])
async def update_organization(org_id: int, body: OrganizationUpdate):
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    org = OrganizationController().update_organization(org_id, data)
    return success(data=org, message="Organización actualizada exitosamente")


@router.delete("/{org_id}", response_model=ApiResponse[None])
async def delete_organization(org_id: int):
    OrganizationController().delete_organization(org_id)
    return empty("Organización desactivada exitosamente")


# ------------------------------------------------------------------
# Miembros
# ------------------------------------------------------------------

@router.get("/{org_id}/members", response_model=ApiResponse[list[OrgMemberOut]])
async def list_members(org_id: int):
    members = OrganizationController().list_members(org_id)
    return success(data=members)


@router.post(
    "/{org_id}/members",
    response_model=ApiResponse[OrgMemberOut],
    status_code=201,
)
async def add_member(org_id: int, body: OrgMemberAdd):
    member = OrganizationController().add_member(
        org_id=org_id,
        user_id=body.user_id,
        role=body.role,
    )
    return success(data=member, message="Miembro agregado exitosamente")


@router.put("/{org_id}/members/{user_id}", response_model=ApiResponse[OrgMemberOut])
async def update_member(org_id: int, user_id: int, body: OrgMemberUpdate):
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    member = OrganizationController().update_member(org_id, user_id, data)
    return success(data=member, message="Miembro actualizado exitosamente")


@router.delete("/{org_id}/members/{user_id}", response_model=ApiResponse[None])
async def remove_member(org_id: int, user_id: int):
    OrganizationController().remove_member(org_id, user_id)
    return empty("Miembro removido de la organización exitosamente")
