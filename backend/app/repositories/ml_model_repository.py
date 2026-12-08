from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ml_model import MLModel


class MLModelRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, model_id: int) -> MLModel | None:
        return self.db.get(MLModel, model_id)

    def get_all(self) -> list[MLModel]:
        statement = (
            select(MLModel)
            .order_by(MLModel.created_at.desc())
        )
        return list(self.db.scalars(statement).all())

    def get_default(self) -> MLModel | None:
        statement = (
            select(MLModel)
            .where(MLModel.is_default.is_(True))
            .order_by(MLModel.id.desc())
        )
        return self.db.scalar(statement)

    def get_active(self) -> MLModel | None:
        statement = (
            select(MLModel)
            .where(
                MLModel.is_active.is_(True),
                MLModel.status == "READY",
            )
            .order_by(MLModel.id.desc())
        )
        return self.db.scalar(statement)

    def create(self, model: MLModel) -> MLModel:
        self.db.add(model)
        self.db.flush()
        self.db.refresh(model)
        return model

    # def activate(self, model: MLModel) -> MLModel:
    #     """
    #     Désactive tous les modèles puis active le modèle choisi.
    #     L'appelant doit gérer le commit ou le rollback.
    #     """

    #     now = datetime.now(timezone.utc)

    #     statement = select(MLModel)
    #     models = self.db.scalars(statement).all()

    #     for existing_model in models:
    #         existing_model.is_active = False

    #     model.is_active = True
    #     model.activated_at = now

    #     self.db.flush()
    #     self.db.refresh(model)

    #     return model

    def get_default_active(self) -> MLModel | None:
        statement = (
            select(MLModel)
            .where(
                MLModel.is_default.is_(True),
                MLModel.is_active.is_(True),
                MLModel.status == "READY",
            )
            .order_by(MLModel.id.desc())
        )

        return self.db.scalar(statement)

    def activate(self, model: MLModel) -> MLModel:
        """
        Désactive tous les modèles puis active celui qui est choisi.
        Le commit est laissé à l'appelant.
        """

        if model.status != "READY":
            raise ValueError(
                "Seuls les modèles READY peuvent être activés."
            )

        models = self.db.scalars(
            select(MLModel)
        ).all()

        for existing_model in models:
            existing_model.is_active = False

        model.is_active = True
        model.activated_at = datetime.now(timezone.utc)

        self.db.flush()
        self.db.refresh(model)

        return model