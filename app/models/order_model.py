from app.core.database import Database


class OrderModel:
    def __init__(self):
        self.db = Database()

    def find_by_id(self, order_id: int) -> dict | None:
        return self.db.execute_query(
            """
            SELECT o.*, p.name AS plan_name, p.slug AS plan_slug,
                   org.name AS organization_name
            FROM orders o
            JOIN plans p ON p.id = o.plan_id
            JOIN organizations org ON org.id = o.organization_id
            WHERE o.id_order = :id
            """,
            {"id": order_id},
            fetchone=True,
        )

    def find_by_org(self, org_id: int) -> list[dict]:
        return self.db.execute_query(
            """
            SELECT o.*, p.name AS plan_name, p.slug AS plan_slug
            FROM orders o
            JOIN plans p ON p.id = o.plan_id
            WHERE o.organization_id = :org_id
            ORDER BY o.created_at DESC
            """,
            {"org_id": org_id},
            fetchone=False,
        )

    def find_all(
        self,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        params: dict = {"limit": limit, "offset": offset}
        where = ""
        if status:
            where = "WHERE o.status = :status"
            params["status"] = status
        return self.db.execute_query(
            f"""
            SELECT o.*, p.name AS plan_name, p.slug AS plan_slug,
                   org.name AS organization_name
            FROM orders o
            JOIN plans p ON p.id = o.plan_id
            JOIN organizations org ON org.id = o.organization_id
            {where}
            ORDER BY o.created_at DESC
            LIMIT :limit OFFSET :offset
            """,
            params,
            fetchone=False,
        )

    def count(self, status: str | None = None) -> int:
        params: dict = {}
        where = ""
        if status:
            where = "WHERE status = :status"
            params["status"] = status
        result = self.db.execute_query(
            f"SELECT COUNT(*) as total FROM orders {where}",
            params,
            fetchone=True,
        )
        return result["total"] if result else 0

    def create(
        self,
        org_id: int,
        plan_id: int,
        order_type: str,
        amount: float,
        currency: str,
        notes: str | None = None,
        created_by: int | None = None,
    ) -> int:
        return self.db.execute_query(
            """
            INSERT INTO orders
                (organization_id, plan_id, type, amount, tax, total, currency, status, notes, created_by)
            VALUES
                (:org_id, :plan_id, :type, :amount, 0, :amount, :currency, 'pending', :notes, :created_by)
            """,
            {
                "org_id": org_id,
                "plan_id": plan_id,
                "type": order_type,
                "amount": amount,
                "currency": currency,
                "notes": notes,
                "created_by": created_by,
            },
        )

    def update_status(self, order_id: int, status: str) -> int:
        return self.db.execute_query(
            "UPDATE orders SET status = :status WHERE id_order = :id",
            {"id": order_id, "status": status},
        )
