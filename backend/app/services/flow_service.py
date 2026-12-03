
from sqlalchemy.orm import Session

from app.repositories.collector_repository import CollectorRepository
from app.repositories.capture_session_repository import (
    CaptureSessionRepository,
)
from app.schemas.flow import FlowBatchRequest


class FlowService:

    def __init__(self, db: Session):
        self.db = db
        self.collectors = CollectorRepository(db)
        self.sessions = CaptureSessionRepository(db)

    def ingest_batch(self, data: FlowBatchRequest):
        # 1. Vérifier le collector
        collector = self.collectors.get_by_id(data.collector_id)

        if collector is None:
            raise LookupError("Collector introuvable.")

        # 2. Vérifier la session
        session = self.sessions.get_by_id(
            data.capture_session_id
        )

        if session is None:
            raise LookupError("Session de capture introuvable.")

        # 3. Vérifier l'appartenance de la session
        if session.collector_id != collector.id:
            raise ValueError(
                "La session n'appartient pas à ce collector."
            )

        # 4. Vérifier que la session est active
        if session.status != "RUNNING":
            raise ValueError(
                "Impossible de transmettre des flows "
                "pour une session inactive."
            )

        # 5. Vérifier les numéros de séquence dans le lot
        sequences = [
            flow.flow_sequence
            for flow in data.flows
        ]

        if len(sequences) != len(set(sequences)):
            raise ValueError(
                "Le lot contient des flow_sequence dupliqués."
            )

        # 6. Enregistrer le nombre de flows reçus
        received_count = len(data.flows)

        try:
            self.sessions.increment_flows_received(
                session=session,
                count=received_count,
            )

            self.db.commit()

        except Exception:
            self.db.rollback()
            raise

        return {
            "received": received_count,
            "processed": received_count,
            "rejected": 0,
            "message": "Lot de flows reçu et validé.",
        }
