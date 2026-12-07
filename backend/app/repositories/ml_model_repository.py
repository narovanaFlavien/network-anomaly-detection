
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ml_model import MLModel


class MLModelRepository:

    def __init__(self, db: Session):
        self.db = db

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
