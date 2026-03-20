import hashlib

from fastapi import APIRouter, Query

from app.controllers.user_controller import UserController
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.utils.pagination import PaginationDep
from app.utils.response import ApiResponse, empty, paginated, success

router = APIRouter(prefix="/users", tags=["Users"])


def _hash_password(password: str) -> str:
    """Hash básico SHA-256. Reemplazar con bcrypt al implementar auth completo."""
    return hashlib.sha256(password.encode()).hexdigest()


@router.get("/", response_model=ApiResponse[list[UserOut]])
async def list_users(
    pagination: PaginationDep,
    is_active: bool | None = Query(None, description="Filtrar por estado activo"),
):
    controller = UserController()
    users = controller.list_users(is_active=is_active)
    # Paginación manual sobre la lista (el modelo no pagina por sí mismo)
    total = len(users)
    start = pagination.offset
    end = start + pagination.size
    return paginated(users[start:end], total=total, pagination=pagination)


@router.post("/", response_model=ApiResponse[UserOut], status_code=201)
async def create_user(body: UserCreate):
    controller = UserController()
    data = body.model_dump()
    data["hashed_password"] = _hash_password(data.pop("password"))
    user = controller.create_user(data)
    return success(data=user, message="Usuario creado exitosamente")


@router.get("/{user_id}", response_model=ApiResponse[UserOut])
async def get_user(user_id: int):
    return success(data=UserController().get_user(user_id))


@router.put("/{user_id}", response_model=ApiResponse[UserOut])
async def update_user(user_id: int, body: UserUpdate):
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    user = UserController().update_user(user_id, data)
    return success(data=user, message="Usuario actualizado exitosamente")


@router.delete("/{user_id}", response_model=ApiResponse[None])
async def delete_user(user_id: int):
    UserController().delete_user(user_id)
    return empty("Usuario desactivado exitosamente")
