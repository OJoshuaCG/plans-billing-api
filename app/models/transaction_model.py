from datetime import datetime

from app.core.database import Database


class TransactionModel:
    def __init__(self):
        self.db = Database()

    def find_by_id(self, transaction_id: int) -> dict | None:
        return self.db.execute_query(
            "SELECT * FROM transactions WHERE id_transaction = :id",
            {"id": transaction_id},
            fetchone=True,
        )

    def find_by_order(self, order_id: int) -> list[dict]:
        return self.db.execute_query(
            "SELECT * FROM transactions WHERE id_order = :id ORDER BY created_at DESC",
            {"id": order_id},
            fetchone=False,
        )

    def create(
        self,
        order_id: int,
        amount: float,
        currency: str,
        status: str = "success",
        payment_method: str = "internal",
        gateway: str = "internal",
        external_ref: str | None = None,
        processed_at: datetime | None = None,
    ) -> int:
        return self.db.execute_query(
            """
            INSERT INTO transactions
                (id_order, amount, currency, status, payment_method, gateway, external_ref, processed_at)
            VALUES
                (:order_id, :amount, :currency, :status, :payment_method, :gateway, :external_ref,
                 COALESCE(:processed_at, NOW()))
            """,
            {
                "order_id": order_id,
                "amount": amount,
                "currency": currency,
                "status": status,
                "payment_method": payment_method,
                "gateway": gateway,
                "external_ref": external_ref,
                "processed_at": processed_at,
            },
        )
