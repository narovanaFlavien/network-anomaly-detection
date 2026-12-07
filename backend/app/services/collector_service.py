
from sqlalchemy.orm import Session

from app.repositories.collector_repository import CollectorRepository
from app.repositories.capture_session_repository import (
    CaptureSessionRepository
)
from app.schemas.capture_session import (
    CaptureSessionCreate,
    CaptureSessionUpdate,
)
from app.schemas.collector import CollectorUpdate


class CollectorService:

    def __init__(self, db: Session):
        self.db = db
        self.collectors = CollectorRepository(db)
        self.sessions = CaptureSessionRepository(db)

    def get_collector(self, collector_id: int):
        collector = self.collectors.get_by_id(collector_id)

        if collector is None:
            raise LookupError("Collector introuvable.")

        return collector

    def get_all_collectors(self):
        return self.collectors.get_all()

    def heartbeat(
        self,
        collector_id: int,
        status: str,
        current_interface: str | None = None,
    ):
        collector = self.get_collector(collector_id)

        allowed_statuses = {
            "STOPPED",
            "IDLE",
            "MONITORING",
            "TRAINING",
            "ERROR",
        }

        if status not in allowed_statuses:
            raise ValueError(f"Statut collector invalide : {status}")

        try:
            collector = self.collectors.update_heartbeat(
                collector=collector,
                status=status,
                current_interface=current_interface,
            )
            self.db.commit()
            return collector

        except Exception:
            self.db.rollback()
            raise

    def start_session(self, data: CaptureSessionCreate):
        collector = self.get_collector(data.collector_id)

        active_session = self.sessions.get_active_by_collector(
            collector.id
        )

        if active_session is not None and collector.status != "IDLE":
            raise ValueError(
                "Ce collector possède déjà une session active."
            )
                
        try:
            if active_session is not None:
                self.sessions.update(
                    active_session,
                    CaptureSessionUpdate(status="STOPPED")
                )

            session = self.sessions.create(data)

            self.collectors.update(
                collector,
                CollectorUpdate(status=data.mode),
            )

            self.db.commit()
            return session

        except Exception:
            self.db.rollback()
            raise

    def stop_session(self, collector_id: int, session_id: int):
        collector = self.get_collector(collector_id)
        session = self.sessions.get_by_id(session_id)

        if session is None:
            raise LookupError("Session introuvable.")

        if session.collector_id != collector.id:
            raise ValueError(
                "Cette session n'appartient pas à ce collector."
            )

        if session.status != "RUNNING":
            raise ValueError("Cette session n'est pas active.")

        try:
            session = self.sessions.finish(session)

            self.collectors.update(
                collector,
                CollectorUpdate(status="IDLE"),
            )

            self.db.commit()
            return session

        except Exception:
            self.db.rollback()
            raise

    def get_sessions(self, collector_id: int):
        self.get_collector(collector_id)

        return self.sessions.get_by_collector(collector_id)
