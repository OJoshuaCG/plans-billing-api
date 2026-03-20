import json

from app.core.database import Database


def _parse_json(row: dict | None, fields: list[str] = ("metadata",)) -> dict | None:
    if not row:
        return row
    for f in fields:
        if f in row and isinstance(row[f], str):
            try:
                row[f] = json.loads(row[f])
            except (json.JSONDecodeError, ValueError):
                pass
    return row


def _parse_json_list(rows: list[dict], fields: list[str] = ("metadata",)) -> list[dict]:
    return [_parse_json(r, fields) for r in rows]


class OrganizationModel:
    def __init__(self):
        self.db = Database()

    # ------------------------------------------------------------------
    # Organizaciones
    # ------------------------------------------------------------------

    def find_by_id(self, org_id: int) -> dict | None:
        row = self.db.execute_query(
            "SELECT * FROM organizations WHERE id = :id",
            {"id": org_id},
            fetchone=True,
        )
        return _parse_json(row)

    def find_by_slug(self, slug: str) -> dict | None:
        row = self.db.execute_query(
            "SELECT * FROM organizations WHERE slug = :slug",
            {"slug": slug},
            fetchone=True,
        )
        return _parse_json(row)

    def find_all(self, is_active: bool | None = None, limit: int = 50, offset: int = 0) -> list[dict]:
        if is_active is None:
            rows = self.db.execute_query(
                "SELECT * FROM organizations ORDER BY created_at DESC LIMIT :limit OFFSET :offset",
                {"limit": limit, "offset": offset},
                fetchone=False,
            )
        else:
            rows = self.db.execute_query(
                "SELECT * FROM organizations WHERE is_active = :is_active "
                "ORDER BY created_at DESC LIMIT :limit OFFSET :offset",
                {"is_active": int(is_active), "limit": limit, "offset": offset},
                fetchone=False,
            )
        return _parse_json_list(rows)

    def count(self, is_active: bool | None = None) -> int:
        if is_active is None:
            result = self.db.execute_query(
                "SELECT COUNT(*) as total FROM organizations", fetchone=True
            )
        else:
            result = self.db.execute_query(
                "SELECT COUNT(*) as total FROM organizations WHERE is_active = :is_active",
                {"is_active": int(is_active)},
                fetchone=True,
            )
        return result["total"] if result else 0

    def create(self, data: dict) -> int:
        if data.get("metadata") and isinstance(data["metadata"], dict):
            data = {**data, "metadata": json.dumps(data["metadata"])}
        return self.db.execute_query(
            """
            INSERT INTO organizations (name, slug, email, phone, country, timezone, is_active, metadata, created_by)
            VALUES (:name, :slug, :email, :phone, :country, :timezone, COALESCE(:is_active, 1), :metadata, :created_by)
            """,
            {
                "name": data["name"],
                "slug": data["slug"],
                "email": data.get("email"),
                "phone": data.get("phone"),
                "country": data.get("country"),
                "timezone": data.get("timezone", "UTC"),
                "is_active": data.get("is_active"),
                "metadata": data.get("metadata"),
                "created_by": data.get("created_by"),
            },
        )

    def update(self, org_id: int, data: dict) -> int:
        if data.get("metadata") and isinstance(data["metadata"], dict):
            data = {**data, "metadata": json.dumps(data["metadata"])}
        set_clause = ", ".join(f"{k} = :{k}" for k in data)
        return self.db.execute_query(
            f"UPDATE organizations SET {set_clause} WHERE id = :_id",
            {**data, "_id": org_id},
        )

    def soft_delete(self, org_id: int) -> int:
        return self.db.execute_query(
            "UPDATE organizations SET is_active = 0 WHERE id = :id",
            {"id": org_id},
        )

    # ------------------------------------------------------------------
    # Miembros
    # ------------------------------------------------------------------

    def find_member(self, org_id: int, user_id: int) -> dict | None:
        return self.db.execute_query(
            """
            SELECT ou.*, u.username, u.email, u.full_name
            FROM organization_users ou
            JOIN users u ON u.id = ou.user_id
            WHERE ou.organization_id = :org_id AND ou.user_id = :user_id
            """,
            {"org_id": org_id, "user_id": user_id},
            fetchone=True,
        )

    def find_members(self, org_id: int) -> list[dict]:
        return self.db.execute_query(
            """
            SELECT ou.*, u.username, u.email, u.full_name
            FROM organization_users ou
            JOIN users u ON u.id = ou.user_id
            WHERE ou.organization_id = :org_id
            ORDER BY ou.created_at ASC
            """,
            {"org_id": org_id},
            fetchone=False,
        )

    def add_member(self, org_id: int, user_id: int, role: str, invited_by: int | None = None) -> int:
        return self.db.execute_query(
            """
            INSERT INTO organization_users (organization_id, user_id, role, invited_by, joined_at)
            VALUES (:org_id, :user_id, :role, :invited_by, NOW())
            """,
            {"org_id": org_id, "user_id": user_id, "role": role, "invited_by": invited_by},
        )

    def update_member(self, org_id: int, user_id: int, data: dict) -> int:
        set_clause = ", ".join(f"{k} = :{k}" for k in data)
        return self.db.execute_query(
            f"UPDATE organization_users SET {set_clause} WHERE organization_id = :org_id AND user_id = :user_id",
            {**data, "org_id": org_id, "user_id": user_id},
        )

    def remove_member(self, org_id: int, user_id: int) -> int:
        return self.db.execute_query(
            "DELETE FROM organization_users WHERE organization_id = :org_id AND user_id = :user_id",
            {"org_id": org_id, "user_id": user_id},
        )
