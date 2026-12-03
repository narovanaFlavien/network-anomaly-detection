
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.capture_session import CaptureSession
from app.schemas.capture_session import (
    CaptureSessionCreate,
    CaptureSessionUpdate,
)


class CaptureSessionRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, session_id: int) -> CaptureSession | None:
        return self.db.get(CaptureSession, session_id)

    def get_all(self) -> list[CaptureSession]:
        statement = select(CaptureSession).order_by(
            CaptureSession.started_at.desc()
        )
        return list(self.db.scalars(statement).all())

    def get_by_collector(
        self,
        collector_id: int
    ) -> list[CaptureSession]:
        statement = (
            select(CaptureSession)
            .where(CaptureSession.collector_id == collector_id)
            .order_by(CaptureSession.started_at.desc())
        )
        return list(self.db.scalars(statement).all())

    def get_active_by_collector(
        self,
        collector_id: int
    ) -> CaptureSession | None:
        statement = (
            select(CaptureSession)
            .where(
                CaptureSession.collector_id == collector_id,
                CaptureSession.status == "RUNNING",
            )
            .order_by(CaptureSession.started_at.desc())
        )
        return self.db.scalar(statement)

    def create(self, data: CaptureSessionCreate) -> CaptureSession:
        session = CaptureSession(**data.model_dump())

        self.db.add(session)
        self.db.flush()
        self.db.refresh(session)

        return session

    def update(
        self,
        session: CaptureSession,
        data: CaptureSessionUpdate
    ) -> CaptureSession:
        updates = data.model_dump(exclude_unset=True)

        for field, value in updates.items():
            setattr(session, field, value)

        self.db.flush()
        self.db.refresh(session)

        return session

    def increment_flows_received(
        self,
        session: CaptureSession,
        count: int
    ) -> CaptureSession:
        if count < 0:
            raise ValueError("count ne peut pas être négatif")

        session.flows_received += count

        self.db.flush()
        self.db.refresh(session)

        return session

    def finish(self, session: CaptureSession) -> CaptureSession:
        session.status = "STOPPED"
        session.ended_at = datetime.now(timezone.utc)

        self.db.flush()
        self.db.refresh(session)

        return session
