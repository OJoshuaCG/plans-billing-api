from app.exceptions import AppHttpException
from app.models.feature_model import FeatureModel
from app.models.plan_model import PlanModel


class PlanController:
    def __init__(self):
        self.plan_model = PlanModel()
        self.feature_model = FeatureModel()

    # ------------------------------------------------------------------
    # Planes
    # ------------------------------------------------------------------

    def get_plan(self, plan_id: int) -> dict:
        plan = self.plan_model.find_by_id(plan_id)
        if not plan:
            raise AppHttpException("Plan no encontrado", 404, {"plan_id": plan_id})
        return plan

    def get_plan_by_slug(self, slug: str) -> dict:
        plan = self.plan_model.find_by_slug(slug)
        if not plan:
            raise AppHttpException("Plan no encontrado", 404, {"slug": slug})
        return plan

    def list_plans(
        self,
        is_active: bool | None,
        is_public: bool | None,
        limit: int,
        offset: int,
    ) -> list[dict]:
        return self.plan_model.find_all(
            is_active=is_active, is_public=is_public, limit=limit, offset=offset
        )

    def count_plans(self, is_active: bool | None, is_public: bool | None) -> int:
        return self.plan_model.count(is_active=is_active, is_public=is_public)

    def create_plan(self, data: dict) -> dict:
        if self.plan_model.find_by_slug(data["slug"]):
            raise AppHttpException(
                "El slug ya está en uso",
                409,
                {"slug": data["slug"]},
            )
        plan_id = self.plan_model.create(data)
        return self.plan_model.find_by_id(plan_id)

    def update_plan(self, plan_id: int, data: dict) -> dict:
        self.get_plan(plan_id)
        if not data:
            raise AppHttpException("No se proporcionaron campos para actualizar", 400)
        self.plan_model.update(plan_id, data)
        return self.plan_model.find_by_id(plan_id)

    def delete_plan(self, plan_id: int) -> None:
        self.get_plan(plan_id)
        self.plan_model.soft_delete(plan_id)

    # ------------------------------------------------------------------
    # Público: planes con features (para el frontend)
    # ------------------------------------------------------------------

    def get_public_plans(self) -> list[dict]:
        return self.plan_model.find_public_plans_with_features()

    def get_public_plan_by_slug(self, slug: str) -> dict:
        plan = self.plan_model.find_public_plan_by_slug_with_features(slug)
        if not plan:
            raise AppHttpException("Plan no encontrado", 404, {"slug": slug})
        return plan

    # ------------------------------------------------------------------
    # Features del plan
    # ------------------------------------------------------------------

    def list_plan_features(self, plan_id: int) -> list[dict]:
        self.get_plan(plan_id)
        return self.plan_model.find_plan_features(plan_id)

    def assign_feature(self, plan_id: int, data: dict) -> dict:
        self.get_plan(plan_id)

        feature = self.feature_model.find_by_id(data["feature_id"])
        if not feature:
            raise AppHttpException(
                "Feature no encontrado",
                404,
                {"feature_id": data["feature_id"]},
            )
        if not feature.get("is_active"):
            raise AppHttpException(
                "No se puede asignar un feature inactivo",
                400,
                {"feature_id": data["feature_id"]},
            )

        existing = self.plan_model.find_plan_feature(plan_id, data["feature_id"])
        if existing:
            raise AppHttpException(
                "El feature ya está asignado a este plan",
                409,
                {"plan_id": plan_id, "feature_id": data["feature_id"]},
            )

        self.plan_model.assign_feature(plan_id, data)
        return self.plan_model.find_plan_feature(plan_id, data["feature_id"])

    def update_plan_feature(self, plan_id: int, feature_id: int, data: dict) -> dict:
        self.get_plan(plan_id)
        existing = self.plan_model.find_plan_feature(plan_id, feature_id)
        if not existing:
            raise AppHttpException(
                "El feature no está asignado a este plan",
                404,
                {"plan_id": plan_id, "feature_id": feature_id},
            )
        if not data:
            raise AppHttpException("No se proporcionaron campos para actualizar", 400)
        self.plan_model.update_plan_feature(plan_id, feature_id, data)
        return self.plan_model.find_plan_feature(plan_id, feature_id)

    def remove_plan_feature(self, plan_id: int, feature_id: int) -> None:
        self.get_plan(plan_id)
        existing = self.plan_model.find_plan_feature(plan_id, feature_id)
        if not existing:
            raise AppHttpException(
                "El feature no está asignado a este plan",
                404,
                {"plan_id": plan_id, "feature_id": feature_id},
            )
        self.plan_model.remove_plan_feature(plan_id, feature_id)
