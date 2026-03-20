from fastapi import APIRouter, Query

from app.controllers.feature_controller import FeatureController
from app.schemas.feature import FeatureCreate, FeatureOut, FeatureUpdate
from app.utils.pagination import PaginationDep
from app.utils.response import ApiResponse, empty, paginated, success

router = APIRouter(prefix="/admin/features", tags=["Admin — Features"])


@router.get("/", response_model=ApiResponse[list[FeatureOut]])
async def list_features(
    pagination: PaginationDep,
    is_active: bool | None = Query(None, description="Filtrar por estado activo"),
    category: str | None = Query(None, description="Filtrar por categoría"),
):
    controller = FeatureController()
    features = controller.list_features(
        is_active=is_active,
        category=category,
        limit=pagination.size,
        offset=pagination.offset,
    )
    total = controller.count_features(is_active=is_active, category=category)
    return paginated(features, total=total, pagination=pagination)


@router.post("/", response_model=ApiResponse[FeatureOut], status_code=201)
async def create_feature(body: FeatureCreate):
    feature = FeatureController().create_feature(body.model_dump())
    return success(data=feature, message="Feature creado exitosamente")


@router.get("/{feature_id}", response_model=ApiResponse[FeatureOut])
async def get_feature(feature_id: int):
    return success(data=FeatureController().get_feature(feature_id))


@router.put("/{feature_id}", response_model=ApiResponse[FeatureOut])
async def update_feature(feature_id: int, body: FeatureUpdate):
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    feature = FeatureController().update_feature(feature_id, data)
    return success(data=feature, message="Feature actualizado exitosamente")


@router.delete("/{feature_id}", response_model=ApiResponse[None])
async def delete_feature(feature_id: int):
    FeatureController().delete_feature(feature_id)
    return empty("Feature desactivado exitosamente")
