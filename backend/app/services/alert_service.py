
from sqlalchemy.orm import Session

from app.repositories.alert_repository import AlertRepository
from app.schemas.alert import AlertCreate, AlertUpdate


class AlertService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = AlertRepository(db)

    def get_alert(self, alert_id: int):
        alert = self.repository.get_by_id(alert_id)

        if alert is None:
            raise LookupError("Alerte introuvable.")

        return alert

    def get_alerts(
        self,
        skip: int = 0,
        limit: int = 50,
        status: str | None = None,
        severity: str | None = None,
        predicted_class: str | None = None,
    ):
        if skip < 0:
            raise ValueError("skip ne peut pas être négatif.")

        if not 1 <= limit <= 100:
            raise ValueError("limit doit être compris entre 1 et 100.")

        alerts = self.repository.get_all(
            skip=skip,
            limit=limit,
            status=status,
            severity=severity,
            predicted_class=predicted_class,
        )

        total = self.repository.count(
            status=status,
            severity=severity,
            predicted_class=predicted_class,
        )

        return {
            "items": alerts,
            "total": total,
            "skip": skip,
            "limit": limit,
        }

    def create_alert(self, data: AlertCreate):
        try:
            alert = self.repository.create(data)
            self.db.commit()
            return alert

        except Exception:
            self.db.rollback()
            raise

    def update_alert(self, alert_id: int, data: AlertUpdate):
        alert = self.get_alert(alert_id)

        try:
            alert = self.repository.update(alert, data)
            self.db.commit()
            return alert

        except Exception:
            self.db.rollback()
            raise
