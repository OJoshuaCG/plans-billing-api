from decimal import Decimal

from app.exceptions import AppHttpException
from app.models.order_model import OrderModel
from app.models.organization_model import OrganizationModel
from app.models.plan_model import PlanModel
from app.models.subscription_model import SubscriptionModel
from app.models.transaction_model import TransactionModel


class SubscriptionController:
    def __init__(self):
        self.sub_model = SubscriptionModel()
        self.plan_model = PlanModel()
        self.org_model = OrganizationModel()
        self.order_model = OrderModel()
        self.tx_model = TransactionModel()

    def _get_org(self, org_id: int) -> dict:
        org = self.org_model.find_by_id(org_id)
        if not org:
            raise AppHttpException("Organización no encontrada", 404, {"org_id": org_id})
        return org

    def get_active_subscription(self, org_id: int) -> dict:
        self._get_org(org_id)
        sub = self.sub_model.find_active_by_org(org_id)
        if not sub:
            raise AppHttpException(
                "La organización no tiene una suscripción activa",
                404,
                {"org_id": org_id},
            )
        return sub

    def list_subscriptions(self, org_id: int) -> list[dict]:
        self._get_org(org_id)
        return self.sub_model.find_all_by_org(org_id)

    def subscribe(self, org_id: int, plan_id: int, overage_enabled: bool) -> dict:
        self._get_org(org_id)

        plan = self.plan_model.find_by_id(plan_id)
        if not plan:
            raise AppHttpException("Plan no encontrado", 404, {"plan_id": plan_id})
        if not plan.get("is_active"):
            raise AppHttpException("El plan no está disponible", 400, {"plan_id": plan_id})

        # Determinar tipo de orden según si ya había suscripción activa
        current = self.sub_model.find_active_by_org(org_id)
        if current:
            if current["plan_id"] == plan_id:
                raise AppHttpException(
                    "La organización ya está suscrita a este plan",
                    409,
                    {"plan_id": plan_id},
                )
            current_price = Decimal(str(current.get("plan_price") or 0))
            new_price = Decimal(str(plan.get("price") or 0))
            order_type = "upgrade" if new_price >= current_price else "downgrade"
            self.sub_model.cancel(current["id"])
        else:
            order_type = "new"

        billing_cycle = plan.get("billing_cycle", "monthly")
        trial_days = int(plan.get("trial_days") or 0)
        price = float(plan.get("price") or 0)
        currency = plan.get("currency", "USD")

        # Para trials el monto es 0; la suscripción empieza en trialing
        amount = 0.0 if trial_days > 0 else price

        # 1. Crear orden en estado pending
        order_id = self.order_model.create(
            org_id=org_id,
            plan_id=plan_id,
            order_type=order_type,
            amount=amount,
            currency=currency,
        )

        # 2. Registrar transacción como exitosa (sin pasarela, flujo interno)
        tx_id = self.tx_model.create(
            order_id=order_id,
            amount=amount,
            currency=currency,
            status="success",
            payment_method="internal",
            gateway="internal",
        )

        # 3. Marcar orden como pagada
        self.order_model.update_status(order_id, "paid")

        # 4. Crear suscripción vinculada a la orden y transacción
        sub_id = self.sub_model.create(
            org_id=org_id,
            plan_id=plan_id,
            billing_cycle=billing_cycle,
            trial_days=trial_days,
            overage_enabled=overage_enabled,
            id_order=order_id,
            id_transaction=tx_id,
        )

        return self.sub_model.find_by_id(sub_id)

    def cancel_subscription(self, org_id: int) -> dict:
        sub = self.get_active_subscription(org_id)
        self.sub_model.cancel(sub["id"])
        return self.sub_model.find_by_id(sub["id"])

    def get_usage(self, org_id: int) -> list[dict]:
        sub = self.get_active_subscription(org_id)
        return self.sub_model.find_usage(sub["id"], sub["current_period_start"])
