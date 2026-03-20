from fastapi import APIRouter, Query

from app.controllers.order_controller import OrderController
from app.schemas.order import OrderOut, OrderWithTransactionOut
from app.utils.pagination import PaginationDep
from app.utils.response import ApiResponse, paginated, success

# ---------------------------------------------------------------------------
# Órdenes de una organización (acceso por org)
# ---------------------------------------------------------------------------
org_router = APIRouter(prefix="/organizations", tags=["Orders"])


@org_router.get(
    "/{org_id}/orders",
    response_model=ApiResponse[list[OrderWithTransactionOut]],
)
async def list_org_orders(org_id: int):
    """Historial de órdenes de una organización con su transacción asociada."""
    orders = OrderController().list_orders_by_org(org_id)
    return success(data=orders)


@org_router.get(
    "/{org_id}/orders/{order_id}",
    response_model=ApiResponse[OrderWithTransactionOut],
)
async def get_org_order(org_id: int, order_id: int):
    """Detalle de una orden específica con su transacción."""
    order = OrderController().get_order_with_transaction(order_id)
    # Validar que la orden pertenezca a la org
    if order["organization_id"] != org_id:
        from app.exceptions import AppHttpException
        raise AppHttpException(
            "La orden no pertenece a esta organización",
            403,
            {"org_id": org_id, "order_id": order_id},
        )
    return success(data=order)


# ---------------------------------------------------------------------------
# Órdenes globales (admin)
# ---------------------------------------------------------------------------
admin_router = APIRouter(prefix="/admin/orders", tags=["Admin — Orders"])


@admin_router.get("/", response_model=ApiResponse[list[OrderOut]])
async def list_all_orders(
    pagination: PaginationDep,
    status: str | None = Query(
        None,
        description="Filtrar por estado: pending, paid, failed, refunded, canceled",
    ),
):
    """Lista todas las órdenes del sistema con filtro opcional por estado."""
    controller = OrderController()
    orders = controller.list_all_orders(
        status=status,
        limit=pagination.size,
        offset=pagination.offset,
    )
    total = controller.count_all_orders(status=status)
    return paginated(orders, total=total, pagination=pagination)


@admin_router.get("/{order_id}", response_model=ApiResponse[OrderWithTransactionOut])
async def get_order(order_id: int):
    """Detalle de una orden con su transacción."""
    order = OrderController().get_order_with_transaction(order_id)
    return success(data=order)
