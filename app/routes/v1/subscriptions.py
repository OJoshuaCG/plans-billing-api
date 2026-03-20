from fastapi import APIRouter

from app.controllers.subscription_controller import SubscriptionController
from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionWithPlanOut,
    UsageOut,
)
from app.utils.response import ApiResponse, success

router = APIRouter(prefix="/organizations", tags=["Subscriptions"])


@router.get(
    "/{org_id}/subscription",
    response_model=ApiResponse[SubscriptionWithPlanOut],
)
async def get_subscription(org_id: int):
    """Retorna la suscripción activa de la organización con datos del plan."""
    sub = SubscriptionController().get_active_subscription(org_id)
    return success(data=sub)


@router.get(
    "/{org_id}/subscriptions",
    response_model=ApiResponse[list[SubscriptionWithPlanOut]],
)
async def list_subscriptions(org_id: int):
    """Historial completo de suscripciones de la organización."""
    subs = SubscriptionController().list_subscriptions(org_id)
    return success(data=subs)


@router.post(
    "/{org_id}/subscription",
    response_model=ApiResponse[SubscriptionWithPlanOut],
    status_code=201,
)
async def subscribe(org_id: int, body: SubscriptionCreate):
    """
    Suscribe la organización a un plan.
    Si ya tiene una suscripción activa, la cancela y crea la nueva
    (upgrade / downgrade).
    """
    sub = SubscriptionController().subscribe(
        org_id=org_id,
        plan_id=body.plan_id,
        overage_enabled=body.overage_enabled,
    )
    return success(data=sub, message="Suscripción creada exitosamente")


@router.delete(
    "/{org_id}/subscription",
    response_model=ApiResponse[SubscriptionWithPlanOut],
)
async def cancel_subscription(org_id: int):
    """Cancela la suscripción activa de la organización."""
    sub = SubscriptionController().cancel_subscription(org_id)
    return success(data=sub, message="Suscripción cancelada exitosamente")


@router.get(
    "/{org_id}/subscription/usage",
    response_model=ApiResponse[list[UsageOut]],
)
async def get_usage(org_id: int):
    """
    Consumo actual de cada feature en el ciclo de facturación activo.
    Útil para mostrar el uso vs. límite en el dashboard del cliente.
    """
    usage = SubscriptionController().get_usage(org_id)
    return success(data=usage)
