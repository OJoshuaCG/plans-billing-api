import json

from app.core.database import Database


def _parse_json(row: dict | None) -> dict | None:
    if not row:
        return row
    if "metadata" in row and isinstance(row["metadata"], str):
        try:
            row["metadata"] = json.loads(row["metadata"])
        except (json.JSONDecodeError, ValueError):
            pass
    return row


def _parse_json_list(rows: list[dict]) -> list[dict]:
    return [_parse_json(r) for r in rows]


class PlanModel:
    def __init__(self):
        self.db = Database()

    # ------------------------------------------------------------------
    # Planes
    # ------------------------------------------------------------------

    def find_by_id(self, plan_id: int) -> dict | None:
        return _parse_json(
            self.db.execute_query(
                "SELECT * FROM plans WHERE id = :id",
                {"id": plan_id},
                fetchone=True,
            )
        )

    def find_by_slug(self, slug: str) -> dict | None:
        return _parse_json(
            self.db.execute_query(
                "SELECT * FROM plans WHERE slug = :slug",
                {"slug": slug},
                fetchone=True,
            )
        )

    def find_all(
        self,
        is_active: bool | None = None,
        is_public: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        conditions = []
        params: dict = {"limit": limit, "offset": offset}

        if is_active is not None:
            conditions.append("is_active = :is_active")
            params["is_active"] = int(is_active)
        if is_public is not None:
            conditions.append("is_public = :is_public")
            params["is_public"] = int(is_public)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = self.db.execute_query(
            f"SELECT * FROM plans {where} ORDER BY sort_order ASC, id ASC LIMIT :limit OFFSET :offset",
            params,
            fetchone=False,
        )
        return _parse_json_list(rows)

    def count(self, is_active: bool | None = None, is_public: bool | None = None) -> int:
        conditions = []
        params: dict = {}

        if is_active is not None:
            conditions.append("is_active = :is_active")
            params["is_active"] = int(is_active)
        if is_public is not None:
            conditions.append("is_public = :is_public")
            params["is_public"] = int(is_public)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        result = self.db.execute_query(
            f"SELECT COUNT(*) as total FROM plans {where}", params, fetchone=True
        )
        return result["total"] if result else 0

    def create(self, data: dict) -> int:
        if data.get("metadata") and isinstance(data["metadata"], dict):
            data = {**data, "metadata": json.dumps(data["metadata"])}
        return self.db.execute_query(
            """
            INSERT INTO plans
                (name, slug, display_name, description, tagline, billing_cycle, price, currency,
                 is_active, is_public, is_featured, color, sort_order, trial_days, metadata, created_by)
            VALUES
                (:name, :slug, :display_name, :description, :tagline, :billing_cycle, :price, :currency,
                 COALESCE(:is_active, 1), COALESCE(:is_public, 1), COALESCE(:is_featured, 0),
                 :color, COALESCE(:sort_order, 0), COALESCE(:trial_days, 0), :metadata, :created_by)
            """,
            {
                "name": data["name"],
                "slug": data["slug"],
                "display_name": data.get("display_name"),
                "description": data.get("description"),
                "tagline": data.get("tagline"),
                "billing_cycle": data.get("billing_cycle", "monthly"),
                "price": data["price"],
                "currency": data.get("currency", "USD"),
                "is_active": data.get("is_active", True),
                "is_public": data.get("is_public", True),
                "is_featured": data.get("is_featured", False),
                "color": data.get("color"),
                "sort_order": data.get("sort_order", 0),
                "trial_days": data.get("trial_days", 0),
                "metadata": data.get("metadata"),
                "created_by": data.get("created_by"),
            },
        )

    def update(self, plan_id: int, data: dict) -> int:
        if data.get("metadata") and isinstance(data["metadata"], dict):
            data = {**data, "metadata": json.dumps(data["metadata"])}
        set_clause = ", ".join(f"{k} = :{k}" for k in data)
        return self.db.execute_query(
            f"UPDATE plans SET {set_clause}, updated_by = :_updated_by WHERE id = :_id",
            {**data, "_id": plan_id, "_updated_by": data.get("updated_by")},
        )

    def soft_delete(self, plan_id: int) -> int:
        return self.db.execute_query(
            "UPDATE plans SET is_active = 0 WHERE id = :id",
            {"id": plan_id},
        )

    # ------------------------------------------------------------------
    # Plan Features
    # ------------------------------------------------------------------

    def find_plan_features(self, plan_id: int) -> list[dict]:
        return self.db.execute_query(
            """
            SELECT pf.*, f.key, f.name as feature_name, f.display_name as feature_display_name,
                   f.value_type, f.unit, f.icon, f.category, f.is_highlighted,
                   f.sort_order as feature_sort_order
            FROM plan_features pf
            JOIN features f ON f.id = pf.feature_id
            WHERE pf.plan_id = :plan_id AND f.is_active = 1
            ORDER BY pf.sort_order ASC, pf.id ASC
            """,
            {"plan_id": plan_id},
            fetchone=False,
        )

    def find_plan_feature(self, plan_id: int, feature_id: int) -> dict | None:
        return self.db.execute_query(
            "SELECT * FROM plan_features WHERE plan_id = :plan_id AND feature_id = :feature_id",
            {"plan_id": plan_id, "feature_id": feature_id},
            fetchone=True,
        )

    def assign_feature(self, plan_id: int, data: dict) -> int:
        return self.db.execute_query(
            """
            INSERT INTO plan_features (plan_id, feature_id, limit_value, display_value, is_enabled, sort_order)
            VALUES (:plan_id, :feature_id, :limit_value, :display_value, COALESCE(:is_enabled, 1), COALESCE(:sort_order, 0))
            """,
            {
                "plan_id": plan_id,
                "feature_id": data["feature_id"],
                "limit_value": data["limit_value"],
                "display_value": data.get("display_value"),
                "is_enabled": data.get("is_enabled", True),
                "sort_order": data.get("sort_order", 0),
            },
        )

    def update_plan_feature(self, plan_id: int, feature_id: int, data: dict) -> int:
        set_clause = ", ".join(f"{k} = :{k}" for k in data)
        return self.db.execute_query(
            f"UPDATE plan_features SET {set_clause} WHERE plan_id = :_plan_id AND feature_id = :_feature_id",
            {**data, "_plan_id": plan_id, "_feature_id": feature_id},
        )

    def remove_plan_feature(self, plan_id: int, feature_id: int) -> int:
        return self.db.execute_query(
            "DELETE FROM plan_features WHERE plan_id = :plan_id AND feature_id = :feature_id",
            {"plan_id": plan_id, "feature_id": feature_id},
        )

    # ------------------------------------------------------------------
    # Endpoint público: planes con features anidados
    # ------------------------------------------------------------------

    def find_public_plans_with_features(self) -> list[dict]:
        """
        Retorna todos los planes públicos y activos con sus features anidados.
        Resultado agrupado por plan; ideal para la página de precios del frontend.
        """
        rows = self.db.execute_query(
            """
            SELECT
                p.id, p.name, p.slug, p.display_name, p.description, p.tagline,
                p.billing_cycle, p.price, p.currency, p.is_featured, p.color,
                p.sort_order, p.trial_days, p.metadata,
                f.id          AS feature_id,
                f.`key`       AS feature_key,
                f.name        AS feature_name,
                f.display_name AS feature_display_name,
                f.category    AS feature_category,
                f.icon        AS feature_icon,
                f.unit        AS feature_unit,
                f.value_type  AS feature_value_type,
                f.sort_order  AS feature_sort_order,
                f.is_highlighted AS feature_is_highlighted,
                pf.limit_value, pf.display_value, pf.is_enabled,
                pf.sort_order AS pf_sort_order
            FROM plans p
            LEFT JOIN plan_features pf ON pf.plan_id = p.id
            LEFT JOIN features f ON f.id = pf.feature_id AND f.is_active = 1
            WHERE p.is_active = 1 AND p.is_public = 1
            ORDER BY p.sort_order ASC, pf.sort_order ASC
            """,
            fetchone=False,
        )

        plans: dict[int, dict] = {}
        for row in rows:
            pid = row["id"]
            if pid not in plans:
                plans[pid] = {
                    "id": row["id"],
                    "name": row["name"],
                    "slug": row["slug"],
                    "display_name": row["display_name"],
                    "description": row["description"],
                    "tagline": row["tagline"],
                    "billing_cycle": row["billing_cycle"],
                    "price": row["price"],
                    "currency": row["currency"],
                    "is_featured": bool(row["is_featured"]),
                    "color": row["color"],
                    "sort_order": row["sort_order"],
                    "trial_days": row["trial_days"],
                    "metadata": (
                        json.loads(row["metadata"])
                        if isinstance(row["metadata"], str) and row["metadata"]
                        else row["metadata"]
                    ),
                    "features": [],
                }
            if row["feature_id"]:
                plans[pid]["features"].append(
                    {
                        "id": row["feature_id"],
                        "key": row["feature_key"],
                        "name": row["feature_name"],
                        "display_name": row["feature_display_name"],
                        "category": row["feature_category"],
                        "icon": row["feature_icon"],
                        "unit": row["feature_unit"],
                        "value_type": row["feature_value_type"],
                        "sort_order": row["feature_sort_order"],
                        "is_highlighted": bool(row["feature_is_highlighted"]),
                        "limit_value": row["limit_value"],
                        "display_value": row["display_value"],
                        "is_enabled": bool(row["is_enabled"]),
                    }
                )

        return list(plans.values())

    def find_public_plan_by_slug_with_features(self, slug: str) -> dict | None:
        """Igual que find_public_plans_with_features pero para un plan por slug."""
        rows = self.db.execute_query(
            """
            SELECT
                p.id, p.name, p.slug, p.display_name, p.description, p.tagline,
                p.billing_cycle, p.price, p.currency, p.is_featured, p.color,
                p.sort_order, p.trial_days, p.metadata,
                f.id          AS feature_id,
                f.`key`       AS feature_key,
                f.name        AS feature_name,
                f.display_name AS feature_display_name,
                f.category    AS feature_category,
                f.icon        AS feature_icon,
                f.unit        AS feature_unit,
                f.value_type  AS feature_value_type,
                f.sort_order  AS feature_sort_order,
                f.is_highlighted AS feature_is_highlighted,
                pf.limit_value, pf.display_value, pf.is_enabled,
                pf.sort_order AS pf_sort_order
            FROM plans p
            LEFT JOIN plan_features pf ON pf.plan_id = p.id
            LEFT JOIN features f ON f.id = pf.feature_id AND f.is_active = 1
            WHERE p.is_active = 1 AND p.is_public = 1 AND p.slug = :slug
            ORDER BY pf.sort_order ASC
            """,
            {"slug": slug},
            fetchone=False,
        )

        if not rows:
            return None

        first = rows[0]
        plan = {
            "id": first["id"],
            "name": first["name"],
            "slug": first["slug"],
            "display_name": first["display_name"],
            "description": first["description"],
            "tagline": first["tagline"],
            "billing_cycle": first["billing_cycle"],
            "price": first["price"],
            "currency": first["currency"],
            "is_featured": bool(first["is_featured"]),
            "color": first["color"],
            "sort_order": first["sort_order"],
            "trial_days": first["trial_days"],
            "metadata": (
                json.loads(first["metadata"])
                if isinstance(first["metadata"], str) and first["metadata"]
                else first["metadata"]
            ),
            "features": [],
        }
        for row in rows:
            if row["feature_id"]:
                plan["features"].append(
                    {
                        "id": row["feature_id"],
                        "key": row["feature_key"],
                        "name": row["feature_name"],
                        "display_name": row["feature_display_name"],
                        "category": row["feature_category"],
                        "icon": row["feature_icon"],
                        "unit": row["feature_unit"],
                        "value_type": row["feature_value_type"],
                        "sort_order": row["feature_sort_order"],
                        "is_highlighted": bool(row["feature_is_highlighted"]),
                        "limit_value": row["limit_value"],
                        "display_value": row["display_value"],
                        "is_enabled": bool(row["is_enabled"]),
                    }
                )
        return plan
