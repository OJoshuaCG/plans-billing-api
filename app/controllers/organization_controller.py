from app.exceptions import AppHttpException
from app.models.organization_model import OrganizationModel
from app.models.user_model import UserModel


class OrganizationController:
    def __init__(self):
        self.org_model = OrganizationModel()
        self.user_model = UserModel()

    # ------------------------------------------------------------------
    # Organizaciones
    # ------------------------------------------------------------------

    def get_organization(self, org_id: int) -> dict:
        org = self.org_model.find_by_id(org_id)
        if not org:
            raise AppHttpException("Organización no encontrada", 404, {"org_id": org_id})
        return org

    def list_organizations(self, is_active: bool | None, limit: int, offset: int) -> list[dict]:
        return self.org_model.find_all(is_active=is_active, limit=limit, offset=offset)

    def count_organizations(self, is_active: bool | None) -> int:
        return self.org_model.count(is_active=is_active)

    def create_organization(self, data: dict) -> dict:
        if self.org_model.find_by_slug(data["slug"]):
            raise AppHttpException(
                "El slug ya está en uso",
                409,
                {"slug": data["slug"]},
            )
        org_id = self.org_model.create(data)
        return self.org_model.find_by_id(org_id)

    def update_organization(self, org_id: int, data: dict) -> dict:
        self.get_organization(org_id)
        if not data:
            raise AppHttpException("No se proporcionaron campos para actualizar", 400)
        self.org_model.update(org_id, data)
        return self.org_model.find_by_id(org_id)

    def delete_organization(self, org_id: int) -> None:
        self.get_organization(org_id)
        self.org_model.soft_delete(org_id)

    # ------------------------------------------------------------------
    # Miembros
    # ------------------------------------------------------------------

    def list_members(self, org_id: int) -> list[dict]:
        self.get_organization(org_id)
        return self.org_model.find_members(org_id)

    def add_member(self, org_id: int, user_id: int, role: str, invited_by: int | None = None) -> dict:
        self.get_organization(org_id)

        user = self.user_model.find_by_id(user_id)
        if not user:
            raise AppHttpException("Usuario no encontrado", 404, {"user_id": user_id})

        existing = self.org_model.find_member(org_id, user_id)
        if existing:
            raise AppHttpException(
                "El usuario ya es miembro de esta organización",
                409,
                {"org_id": org_id, "user_id": user_id},
            )

        self.org_model.add_member(org_id, user_id, role, invited_by)
        return self.org_model.find_member(org_id, user_id)

    def update_member(self, org_id: int, user_id: int, data: dict) -> dict:
        self.get_organization(org_id)
        existing = self.org_model.find_member(org_id, user_id)
        if not existing:
            raise AppHttpException(
                "Miembro no encontrado en esta organización",
                404,
                {"org_id": org_id, "user_id": user_id},
            )
        if not data:
            raise AppHttpException("No se proporcionaron campos para actualizar", 400)
        self.org_model.update_member(org_id, user_id, data)
        return self.org_model.find_member(org_id, user_id)

    def remove_member(self, org_id: int, user_id: int) -> None:
        self.get_organization(org_id)
        existing = self.org_model.find_member(org_id, user_id)
        if not existing:
            raise AppHttpException(
                "Miembro no encontrado en esta organización",
                404,
                {"org_id": org_id, "user_id": user_id},
            )
        self.org_model.remove_member(org_id, user_id)
