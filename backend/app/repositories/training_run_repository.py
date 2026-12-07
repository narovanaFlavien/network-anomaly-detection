from sqlalchemy import select
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.models.training_run import TrainingRun


class TrainingRunRepository:

    def __init__(self, db: Session):
        self.db = db

    def create(self, capture_session_id: int) -> TrainingRun:

        training_run = TrainingRun(
            capture_session_id=capture_session_id,
            status="COLLECTING",
        )

        self.db.add(training_run)
        self.db.flush()
        self.db.refresh(training_run)

        return training_run

    def get_by_id(self, run_id: int) -> TrainingRun | None:
        return self.db.get(TrainingRun, run_id)

    def get_by_capture_session(
        self,
        capture_session_id: int,
    ) -> TrainingRun | None:

        statement = select(TrainingRun).where(
            TrainingRun.capture_session_id == capture_session_id
        )

        return self.db.scalar(statement)

    def get_all(self) -> list[TrainingRun]:

        statement = select(TrainingRun).order_by(
            TrainingRun.started_at.desc()
        )

        return list(self.db.scalars(statement).all())

    def update_status(
        self,
        run: TrainingRun,
        status: str,
        error_message: str | None = None,
    ) -> TrainingRun:

        run.status = status
        run.error_message = error_message

        if status in {"READY", "FAILED", "REJECTED", "COMPLETED"}:
            run.completed_at = datetime.now(timezone.utc)

        self.db.flush()
        self.db.refresh(run)

        return run

    def add_flows(
        self,
        run: TrainingRun,
        count: int,
        dataset_path: str,
    ) -> TrainingRun:
        run.total_flows += count
        run.normal_flows += count
        run.dataset_path = dataset_path

        self.db.flush()
        return run
