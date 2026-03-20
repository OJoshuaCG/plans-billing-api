from app.exceptions import AppHttpException
from app.models.feature_model import FeatureModel


class FeatureController:
    def __init__(self):
        self.feature_model = FeatureModel()

    def get_feature(self, feature_id: int) -> dict:
        feature = self.feature_model.find_by_id(feature_id)
        if not feature:
            raise AppHttpException("Feature no encontrado", 404, {"feature_id": feature_id})
        return feature

    def list_features(
        self,
        is_active: bool | None,
        category: str | None,
        limit: int,
        offset: int,
    ) -> list[dict]:
        return self.feature_model.find_all(
            is_active=is_active, category=category, limit=limit, offset=offset
        )

    def count_features(self, is_active: bool | None, category: str | None) -> int:
        return self.feature_model.count(is_active=is_active, category=category)

    def create_feature(self, data: dict) -> dict:
        if self.feature_model.find_by_key(data["key"]):
            raise AppHttpException(
                "La clave del feature ya existe",
                409,
                {"key": data["key"]},
            )
        feature_id = self.feature_model.create(data)
        return self.feature_model.find_by_id(feature_id)

    def update_feature(self, feature_id: int, data: dict) -> dict:
        self.get_feature(feature_id)
        if not data:
            raise AppHttpException("No se proporcionaron campos para actualizar", 400)
        self.feature_model.update(feature_id, data)
        return self.feature_model.find_by_id(feature_id)

    def delete_feature(self, feature_id: int) -> None:
        self.get_feature(feature_id)
        self.feature_model.soft_delete(feature_id)
