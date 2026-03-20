from calendar import monthrange
from datetime import datetime

from app.core.database import Database


def _next_period_end(start: datetime, billing_cycle: str) -> datetime:
    """Calcula la fecha de fin del ciclo según el tipo de facturación."""
    if billing_cycle == "yearly":
        try:
            return start.replace(year=start.year + 1)
        except ValueError:
            return start.replace(year=start.year + 1, day=28)
    elif billing_cycle == "one_time":
        # one_time: ciclo de 99 años (no renueva)
        return start.replace(year=start.year + 99)
    else:
        # monthly por defecto
        month = start.month % 12 + 1
        year = start.year + (1 if start.month == 12 else 0)
        day = min(start.day, monthrange(year, month)[1])
        return start.replace(year=year, month=month, day=day)


class SubscriptionModel:
    def __init__(self):
        self.db = Database()

    # ------------------------------------------------------------------
    # Suscripciones
    # ------------------------------------------------------------------

    def find_by_id(self, sub_id: int) -> dict | None:
        return self.db.execute_query(
            """
            SELECT s.*,
                   p.name AS plan_name, p.slug AS plan_slug,
                   p.display_name AS plan_display_name,
                   p.price AS plan_price, p.currency AS plan_currency,
                   p.billing_cycle AS plan_billing_cycle
            FROM subscriptions s
            JOIN plans p ON p.id = s.plan_id
            WHERE s.id = :id
            """,
            {"id": sub_id},
            fetchone=True,
        )

    def find_active_by_org(self, org_id: int) -> dict | None:
        return self.db.execute_query(
            """
            SELECT s.*,
                   p.name AS plan_name, p.slug AS plan_slug,
                   p.display_name AS plan_display_name,
                   p.price AS plan_price, p.currency AS plan_currency,
                   p.billing_cycle AS plan_billing_cycle
            FROM subscriptions s
            JOIN plans p ON p.id = s.plan_id
            WHERE s.organization_id = :org_id
              AND s.status IN ('active', 'trialing', 'past_due')
            ORDER BY s.created_at DESC
            LIMIT 1
            """,
            {"org_id": org_id},
            fetchone=True,
        )

    def find_all_by_org(self, org_id: int) -> list[dict]:
        return self.db.execute_query(
            """
            SELECT s.*,
                   p.name AS plan_name, p.slug AS plan_slug,
                   p.price AS plan_price, p.currency AS plan_currency,
                   p.billing_cycle AS plan_billing_cycle
            FROM subscriptions s
            JOIN plans p ON p.id = s.plan_id
            WHERE s.organization_id = :org_id
            ORDER BY s.created_at DESC
            """,
            {"org_id": org_id},
            fetchone=False,
        )

    def create(
        self,
        org_id: int,
        plan_id: int,
        billing_cycle: str,
        trial_days: int,
        overage_enabled: bool,
        id_order: int | None = None,
        id_transaction: int | None = None,
    ) -> int:
        now = datetime.utcnow()
        period_start = now
        period_end = _next_period_end(now, billing_cycle)

        status = "active"
        trial_ends_at = None
        if trial_days and trial_days > 0:
            from datetime import timedelta
            status = "trialing"
            trial_ends_at = now + timedelta(days=trial_days)

        return self.db.execute_query(
            """
            INSERT INTO subscriptions
                (organization_id, plan_id, status, current_period_start, current_period_end,
                 trial_ends_at, overage_enabled, id_order, id_transaction)
            VALUES
                (:org_id, :plan_id, :status, :period_start, :period_end,
                 :trial_ends_at, :overage_enabled, :id_order, :id_transaction)
            """,
            {
                "org_id": org_id,
                "plan_id": plan_id,
                "status": status,
                "period_start": period_start,
                "period_end": period_end,
                "trial_ends_at": trial_ends_at,
                "overage_enabled": int(overage_enabled),
                "id_order": id_order,
                "id_transaction": id_transaction,
            },
        )

    def cancel(self, sub_id: int) -> int:
        return self.db.execute_query(
            """
            UPDATE subscriptions
            SET status = 'canceled', canceled_at = NOW()
            WHERE id = :id
            """,
            {"id": sub_id},
        )

    def update_status(self, sub_id: int, status: str) -> int:
        return self.db.execute_query(
            "UPDATE subscriptions SET status = :status WHERE id = :id",
            {"id": sub_id, "status": status},
        )

    # ------------------------------------------------------------------
    # Uso de features (usage_records)
    # ------------------------------------------------------------------

    def find_usage(self, sub_id: int, period_start: datetime) -> list[dict]:
        """Consumo de todos los features en el ciclo activo."""
        return self.db.execute_query(
            """
            SELECT ur.*, f.key AS feature_key, f.name AS feature_name,
                   f.display_name AS feature_display_name, f.unit,
                   pf.limit_value
            FROM usage_records ur
            JOIN features f ON f.id = ur.feature_id
            JOIN subscriptions s ON s.id = ur.subscription_id
            LEFT JOIN plan_features pf ON pf.plan_id = s.plan_id AND pf.feature_id = ur.feature_id
            WHERE ur.subscription_id = :sub_id AND ur.period_start = :period_start
            ORDER BY f.category ASC, f.sort_order ASC
            """,
            {"sub_id": sub_id, "period_start": period_start},
            fetchone=False,
        )

    def upsert_usage(
        self,
        sub_id: int,
        feature_id: int,
        period_start: datetime,
        period_end: datetime,
        quantity_delta: float,
    ) -> int:
        """Incrementa el contador de uso. Crea el registro si no existe."""
        return self.db.execute_query(
            """
            INSERT INTO usage_records (subscription_id, feature_id, period_start, period_end, quantity)
            VALUES (:sub_id, :feature_id, :period_start, :period_end, :qty)
            ON DUPLICATE KEY UPDATE quantity = quantity + :qty
            """,
            {
                "sub_id": sub_id,
                "feature_id": feature_id,
                "period_start": period_start,
                "period_end": period_end,
                "qty": quantity_delta,
            },
        )
