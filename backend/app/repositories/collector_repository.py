
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.collector import Collector
from app.schemas.collector import CollectorCreate, CollectorUpdate


class CollectorRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, collector_id: int) -> Collector | None:
        return self.db.get(Collector, collector_id)

    def get_by_key(self, collector_key: str) -> Collector | None:
        statement = select(Collector).where(
            Collector.collector_key == collector_key
        )
        return self.db.scalar(statement)

    def get_all(self) -> list[Collector]:
        statement = select(Collector).order_by(Collector.id)
        return list(self.db.scalars(statement).all())

    def create(self, data: CollectorCreate) -> Collector:
        collector = Collector(**data.model_dump())

        self.db.add(collector)
        self.db.flush()
        self.db.refresh(collector)

        return collector

    def update(
        self,
        collector: Collector,
        data: CollectorUpdate
    ) -> Collector:
        updates = data.model_dump(exclude_unset=True)

        for field, value in updates.items():
            setattr(collector, field, value)

        self.db.flush()
        self.db.refresh(collector)

        return collector

    def update_heartbeat(
        self,
        collector: Collector,
        status: str,
        current_interface: str | None = None
    ) -> Collector:
        collector.status = status
        collector.current_interface = current_interface
        collector.last_seen_at = datetime.now(timezone.utc)

        self.db.flush()
        self.db.refresh(collector)

        return collector

    def delete(self, collector: Collector) -> None:
        self.db.delete(collector)
        self.db.flush()
