
from sqlalchemy.orm import Session

from app.repositories.collector_repository import CollectorRepository
from app.repositories.capture_session_repository import (
    CaptureSessionRepository,
)
from app.repositories.alert_repository import AlertRepository
from app.repositories.ml_model_repository import MLModelRepository

from app.schemas.flow import FlowBatchRequest
# from app.schemas.alert import AlertCreate

from app.repositories.training_run_repository import (
    TrainingRunRepository,
)
from app.services.training_run_service import TrainingRunService
from app.services.training_dataset_service import TrainingDatasetService

from app.schemas.alert import AlertCreate, AlertResponse

class FlowService:

    def __init__(self, db: Session, ml_service, active_model_id: int,):
        self.db = db
        self.ml_service = ml_service
        self.active_model_id = active_model_id

        self.collectors = CollectorRepository(db)
        self.sessions = CaptureSessionRepository(db)
        self.alerts = AlertRepository(db)
        self.ml_models = MLModelRepository(db)
        self.training_runs = TrainingRunRepository(db)
        self.training_dataset = TrainingDatasetService()

    @staticmethod
    def _get_protocol_name(protocol: int) -> str:
        protocols = {
            1: "ICMP",
            6: "TCP",
            17: "UDP",
            58: "ICMPv6",
        }

        return protocols.get(
            protocol,
            f"IP-{protocol}",
        )

    @staticmethod
    def _get_alert_details(predicted_class: str):
        """
        Retourne la gravité et le message associés
        à la classe prédite.
        """

        details = {
            "SSH": {
                "severity": "MEDIUM",
                "message": (
                    "Communication SSH détectée. "
                    "Cette activité est signalée pour surveillance."
                ),
            },
            "PORT_SCAN": {
                "severity": "HIGH",
                "message": (
                    "Comportement caractéristique d'un scan "
                    "de ports détecté."
                ),
            },
            "UNKNOWN": {
                "severity": "LOW",
                "message": (
                    "Classification incertaine. "
                    "Le flow nécessite une vérification."
                ),
            },
        }

        return details.get(predicted_class)

    def _create_alert(
        self,
        flow,
        prediction: dict,
        session_id: int,
        model_id: int,
    ):
        predicted_class = prediction["predicted_class"]

        # NORMAL ne génère pas d'alerte
        if predicted_class == "NORMAL":
            return None

        details = self._get_alert_details(predicted_class)

        if details is None:
            raise ValueError(
                f"Classe prédite non prise en charge : "
                f"{predicted_class}"
            )

        # Données du flow au format JSON
        flow_data = flow.model_dump(mode="json")

        # Informations utiles pour analyser l'alerte
        flow_summary = {
            "flow_sequence": flow.flow_sequence,
            "captured_at": flow_data["captured_at"],
            "raw_predicted_class": prediction[
                "raw_predicted_class"
            ],
            "probabilities": prediction["probabilities"],
            "features": {
                feature: flow_data.get(feature)
                for feature in self.ml_service.raw_feature_names
            },
        }

        alert_data = AlertCreate(
            session_id=session_id,
            model_id=model_id,

            src_ip=str(flow.src_ip),
            dst_ip=str(flow.dst_ip),

            src_port=flow.src_port,
            dst_port=flow.dst_port,

            protocol=self._get_protocol_name(flow.protocol),

            predicted_class=predicted_class,
            confidence=prediction["confidence"],

            severity=details["severity"],
            message=details["message"],

            flow_summary=flow_summary,
        )

        return self.alerts.create(alert_data)

    def ingest_batch(self, data: FlowBatchRequest):

        # 1. Vérifier le collector
        collector = self.collectors.get_by_id(
            data.collector_id
        )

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

        # 5. Vérifier les séquences dans le lot
        sequences = [
            flow.flow_sequence
            for flow in data.flows
        ]

        if len(sequences) != len(set(sequences)):
            raise ValueError(
                "Le lot contient des flow_sequence dupliqués."
            )
        # Mode TRAINING : sauvegarder les flows sans prédiction.
        if session.mode == "TRAINING":

            training_run = self.training_runs.get_by_capture_session(
                session.id
            )

            if training_run is None:
                raise LookupError(
                    "Session d'apprentissage introuvable."
                )

            if training_run.status != "COLLECTING":
                raise ValueError(
                    "Cette session d'apprentissage n'accepte plus de flows."
                )

            flow_data = [
                flow.model_dump(mode="json")
                for flow in data.flows
            ]

            dataset_path = self.training_dataset.append_normal_flows(
                training_run_id=training_run.id,
                flows=flow_data,
                feature_names=self.ml_service.raw_feature_names,
            )

            try:
                count = len(flow_data)

                self.sessions.increment_flows_received(
                    session=session,
                    count=count,
                )

                self.training_runs.add_flows(
                    run=training_run,
                    count=count,
                    dataset_path=dataset_path,
                )

                self.db.commit()

            except Exception:
                self.db.rollback()
                raise

            return {
                "received": count,
                "processed": 0,
                "rejected": 0,
                "alerts_created": 0,
                "message": "Flows enregistrés dans le dataset d'apprentissage.",
            }

        # Le mode MONITORING continue ensuite avec le traitement actuel.
        if session.mode != "MONITORING":
            raise ValueError("Mode de capture non pris en charge.")
        # 6. Récupérer le modèle actif associé au service chargé
        # active_model = self.ml_models.get_default_active()

        # if active_model is None:
        #     raise RuntimeError(
        #         "Aucun modèle Extra Trees par défaut actif "
        #         "dans ml_models. Exécute scripts/init_collector.py."
        #     )

        # Sauvegarder les identifiants avant de terminer
        # la transaction de lecture.
        session_id = session.id
        model_id = model_id = self.active_model_id

        received_count = len(data.flows)
        processed_count = 0
        alerts_created = 0
        created_alerts = []

        try:
            # --------------------------------------------------
            # 1. Terminer la transaction de lecture
            # --------------------------------------------------

            self.db.commit()

            # --------------------------------------------------
            # 2. Effectuer toutes les prédictions ML
            # --------------------------------------------------

            predictions = []

            for flow in data.flows:

                prediction = self.ml_service.predict_flow(flow)

                predictions.append(prediction)
                processed_count += 1

            # --------------------------------------------------
            # 3. Enregistrer les alertes
            # --------------------------------------------------

            for flow, prediction in zip(data.flows, predictions):

                alert = self._create_alert(
                    flow=flow,
                    prediction=prediction,
                    session_id=session_id,
                    model_id=model_id,
                )

                if alert is not None:
                    alerts_created += 1
                    # Préparer le message avant le commit.
                    # Il sera diffusé uniquement après le commit réussi.
                    alert_data = AlertResponse.model_validate(
                        alert
                    ).model_dump(mode="json")

                    created_alerts.append(alert_data)

            # --------------------------------------------------
            # 4. Mettre à jour la session
            # --------------------------------------------------

            session = self.sessions.get_by_id(session_id)

            if session is None:
                raise LookupError(
                    "La session de capture n'existe plus."
                )

            self.sessions.increment_flows_received(
                session=session,
                count=received_count,
            )

            # --------------------------------------------------
            # 5. Valider les modifications
            # --------------------------------------------------

            self.db.commit()

        except Exception:
            self.db.rollback()
            raise

        return {
            "received": received_count,
            "processed": processed_count,
            "rejected": 0,
            "alerts_created": alerts_created,
            "message": (
                "Lot de flows analysé et traité avec succès."
            ),
            "_created_alerts": created_alerts,
        }
