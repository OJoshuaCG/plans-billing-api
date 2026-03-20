from app.exceptions import AppHttpException
from app.models.order_model import OrderModel
from app.models.organization_model import OrganizationModel
from app.models.transaction_model import TransactionModel


class OrderController:
    def __init__(self):
        self.order_model = OrderModel()
        self.tx_model = TransactionModel()
        self.org_model = OrganizationModel()

    def get_order(self, order_id: int) -> dict:
        order = self.order_model.find_by_id(order_id)
        if not order:
            raise AppHttpException("Orden no encontrada", 404, {"order_id": order_id})
        return order

    def get_order_with_transaction(self, order_id: int) -> dict:
        order = self.get_order(order_id)
        transactions = self.tx_model.find_by_order(order_id)
        # Adjuntar la transacción más reciente (la exitosa si existe)
        order["transaction"] = transactions[0] if transactions else None
        return order

    def list_orders_by_org(self, org_id: int) -> list[dict]:
        org = self.org_model.find_by_id(org_id)
        if not org:
            raise AppHttpException("Organización no encontrada", 404, {"org_id": org_id})
        orders = self.order_model.find_by_org(org_id)
        # Adjuntar transacción principal a cada orden
        for order in orders:
            transactions = self.tx_model.find_by_order(order["id_order"])
            order["transaction"] = transactions[0] if transactions else None
        return orders

    def list_all_orders(self, status: str | None, limit: int, offset: int) -> list[dict]:
        return self.order_model.find_all(status=status, limit=limit, offset=offset)

    def count_all_orders(self, status: str | None) -> int:
        return self.order_model.count(status=status)
