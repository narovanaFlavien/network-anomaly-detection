
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.schemas.alert import AlertCreate, AlertUpdate


class AlertRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, alert_id: int) -> Alert | None:
        return self.db.get(Alert, alert_id)

    def get_all(
        self,
        skip: int = 0,
        limit: int = 50,
        status: str | None = None,
        severity: str | None = None,
        predicted_class: str | None = None,
    ) -> list[Alert]:

        statement = select(Alert)

        if status:
            statement = statement.where(Alert.status == status)

        if severity:
            statement = statement.where(Alert.severity == severity)

        if predicted_class:
            statement = statement.where(
                Alert.predicted_class == predicted_class
            )

        statement = (
            statement
            .order_by(Alert.detected_at.desc())
            .offset(skip)
            .limit(limit)
        )

        return list(self.db.scalars(statement).all())

    def count(
        self,
        status: str | None = None,
        severity: str | None = None,
        predicted_class: str | None = None,
    ) -> int:

        statement = select(func.count(Alert.id))

        if status:
            statement = statement.where(Alert.status == status)

        if severity:
            statement = statement.where(Alert.severity == severity)

        if predicted_class:
            statement = statement.where(
                Alert.predicted_class == predicted_class
            )

        return self.db.scalar(statement) or 0

    def create(self, data: AlertCreate) -> Alert:
        alert = Alert(**data.model_dump())

        self.db.add(alert)
        self.db.flush()
        self.db.refresh(alert)

        return alert

    def update(
        self,
        alert: Alert,
        data: AlertUpdate
    ) -> Alert:
        updates = data.model_dump(exclude_unset=True)

        for field, value in updates.items():
            setattr(alert, field, value)

        self.db.flush()
        self.db.refresh(alert)

        return alert

    def delete(self, alert: Alert) -> None:
        self.db.delete(alert)
        self.db.flush()
