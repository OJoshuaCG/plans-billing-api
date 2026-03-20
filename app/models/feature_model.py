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


class FeatureModel:
    def __init__(self):
        self.db = Database()

    def find_by_id(self, feature_id: int) -> dict | None:
        return _parse_json(
            self.db.execute_query(
                "SELECT * FROM features WHERE id = :id",
                {"id": feature_id},
                fetchone=True,
            )
        )

    def find_by_key(self, key: str) -> dict | None:
        return _parse_json(
            self.db.execute_query(
                "SELECT * FROM features WHERE `key` = :key",
                {"key": key},
                fetchone=True,
            )
        )

    def find_all(
        self,
        is_active: bool | None = None,
        category: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        conditions = []
        params: dict = {"limit": limit, "offset": offset}

        if is_active is not None:
            conditions.append("is_active = :is_active")
            params["is_active"] = int(is_active)
        if category:
            conditions.append("category = :category")
            params["category"] = category

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = self.db.execute_query(
            f"SELECT * FROM features {where} ORDER BY category ASC, sort_order ASC LIMIT :limit OFFSET :offset",
            params,
            fetchone=False,
        )
        return _parse_json_list(rows)

    def count(self, is_active: bool | None = None, category: str | None = None) -> int:
        conditions = []
        params: dict = {}

        if is_active is not None:
            conditions.append("is_active = :is_active")
            params["is_active"] = int(is_active)
        if category:
            conditions.append("category = :category")
            params["category"] = category

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        result = self.db.execute_query(
            f"SELECT COUNT(*) as total FROM features {where}", params, fetchone=True
        )
        return result["total"] if result else 0

    def create(self, data: dict) -> int:
        if data.get("metadata") and isinstance(data["metadata"], dict):
            data = {**data, "metadata": json.dumps(data["metadata"])}
        return self.db.execute_query(
            """
            INSERT INTO features
                (`key`, name, display_name, description, value_type, unit, icon, category,
                 sort_order, is_highlighted, is_active, metadata, created_by)
            VALUES
                (:key, :name, :display_name, :description, :value_type, :unit, :icon, :category,
                 COALESCE(:sort_order, 0), COALESCE(:is_highlighted, 0), COALESCE(:is_active, 1),
                 :metadata, :created_by)
            """,
            {
                "key": data["key"],
                "name": data["name"],
                "display_name": data.get("display_name"),
                "description": data.get("description"),
                "value_type": data["value_type"],
                "unit": data.get("unit"),
                "icon": data.get("icon"),
                "category": data.get("category"),
                "sort_order": data.get("sort_order", 0),
                "is_highlighted": data.get("is_highlighted", False),
                "is_active": data.get("is_active", True),
                "metadata": data.get("metadata"),
                "created_by": data.get("created_by"),
            },
        )

    def update(self, feature_id: int, data: dict) -> int:
        if data.get("metadata") and isinstance(data["metadata"], dict):
            data = {**data, "metadata": json.dumps(data["metadata"])}
        set_clause = ", ".join(f"{k} = :{k}" for k in data)
        return self.db.execute_query(
            f"UPDATE features SET {set_clause}, updated_by = :_updated_by WHERE id = :_id",
            {**data, "_id": feature_id, "_updated_by": data.get("updated_by")},
        )

    def soft_delete(self, feature_id: int) -> int:
        return self.db.execute_query(
            "UPDATE features SET is_active = 0 WHERE id = :id",
            {"id": feature_id},
        )
