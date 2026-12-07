from sqlalchemy.orm import Session

from app.repositories.training_run_repository import (
    TrainingRunRepository,
)


class TrainingRunService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = TrainingRunRepository(db)

    def create(self, capture_session_id: int):
        try:
            return self.repository.create(capture_session_id)
        except Exception:
            self.db.rollback()
            raise

    def get_by_id(self, run_id: int):
        run = self.repository.get_by_id(run_id)

        if run is None:
            raise LookupError("Session d'apprentissage introuvable.")

        return run

    def get_all(self):
        return self.repository.get_all()

    def get_by_capture_session(self, capture_session_id: int):
        return self.repository.get_by_capture_session(
            capture_session_id
        )
    
    def add_flows(
        self,
        run,
        count: int,
        dataset_path: str,
    ):
        return self.repository.add_flows(
            run=run,
            count=count,
            dataset_path=dataset_path,
        )
