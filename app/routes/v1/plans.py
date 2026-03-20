from fastapi import APIRouter, Query

from app.controllers.plan_controller import PlanController
from app.schemas.plan import (
    PlanCreate,
    PlanFeatureAssign,
    PlanFeatureOut,
    PlanFeatureUpdate,
    PlanOut,
    PlanUpdate,
    PlanWithFeaturesOut,
)
from app.utils.pagination import PaginationDep
from app.utils.response import ApiResponse, empty, paginated, success

# ---------------------------------------------------------------------------
# Router público — para el frontend (sin prefijo /admin)
# ---------------------------------------------------------------------------
public_router = APIRouter(prefix="/plans", tags=["Plans — Público"])


@public_router.get("/", response_model=ApiResponse[list[PlanWithFeaturesOut]])
async def list_public_plans():
    """
    Lista todos los planes activos y públicos junto a sus features.
    Diseñado para la página de precios del frontend.
    """
    plans = PlanController().get_public_plans()
    return success(data=plans)


@public_router.get("/{slug}", response_model=ApiResponse[PlanWithFeaturesOut])
async def get_public_plan(slug: str):
    """Detalle de un plan activo con sus features. Identificado por slug."""
    plan = PlanController().get_public_plan_by_slug(slug)
    return success(data=plan)


# ---------------------------------------------------------------------------
# Router admin — gestión interna de planes
# ---------------------------------------------------------------------------
admin_router = APIRouter(prefix="/admin/plans", tags=["Admin — Plans"])


@admin_router.get("/", response_model=ApiResponse[list[PlanOut]])
async def list_plans(
    pagination: PaginationDep,
    is_active: bool | None = Query(None, description="Filtrar por estado activo"),
    is_public: bool | None = Query(None, description="Filtrar por visibilidad"),
):
    controller = PlanController()
    plans = controller.list_plans(
        is_active=is_active,
        is_public=is_public,
        limit=pagination.size,
        offset=pagination.offset,
    )
    total = controller.count_plans(is_active=is_active, is_public=is_public)
    return paginated(plans, total=total, pagination=pagination)


@admin_router.post("/", response_model=ApiResponse[PlanOut], status_code=201)
async def create_plan(body: PlanCreate):
    plan = PlanController().create_plan(body.model_dump())
    return success(data=plan, message="Plan creado exitosamente")


@admin_router.get("/{plan_id}", response_model=ApiResponse[PlanOut])
async def get_plan(plan_id: int):
    return success(data=PlanController().get_plan(plan_id))


@admin_router.put("/{plan_id}", response_model=ApiResponse[PlanOut])
async def update_plan(plan_id: int, body: PlanUpdate):
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    plan = PlanController().update_plan(plan_id, data)
    return success(data=plan, message="Plan actualizado exitosamente")


@admin_router.delete("/{plan_id}", response_model=ApiResponse[None])
async def delete_plan(plan_id: int):
    PlanController().delete_plan(plan_id)
    return empty("Plan desactivado exitosamente")


# ------------------------------------------------------------------
# Features del plan (admin)
# ------------------------------------------------------------------

@admin_router.get("/{plan_id}/features", response_model=ApiResponse[list[PlanFeatureOut]])
async def list_plan_features(plan_id: int):
    features = PlanController().list_plan_features(plan_id)
    return success(data=features)


@admin_router.post(
    "/{plan_id}/features",
    response_model=ApiResponse[PlanFeatureOut],
    status_code=201,
)
async def assign_feature_to_plan(plan_id: int, body: PlanFeatureAssign):
    pf = PlanController().assign_feature(plan_id, body.model_dump())
    return success(data=pf, message="Feature asignado al plan exitosamente")


@admin_router.put(
    "/{plan_id}/features/{feature_id}",
    response_model=ApiResponse[PlanFeatureOut],
)
async def update_plan_feature(plan_id: int, feature_id: int, body: PlanFeatureUpdate):
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    pf = PlanController().update_plan_feature(plan_id, feature_id, data)
    return success(data=pf, message="Feature del plan actualizado exitosamente")


@admin_router.delete(
    "/{plan_id}/features/{feature_id}",
    response_model=ApiResponse[None],
)
async def remove_feature_from_plan(plan_id: int, feature_id: int):
    PlanController().remove_plan_feature(plan_id, feature_id)
    return empty("Feature removido del plan exitosamente")
