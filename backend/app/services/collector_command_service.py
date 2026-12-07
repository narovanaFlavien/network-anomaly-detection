
from sqlalchemy.orm import Session

from app.models.collector_command import CollectorCommand
from app.repositories.collector_repository import CollectorRepository
from app.repositories.collector_command_repository import (
    CollectorCommandRepository,
)
from app.schemas.capture_session import CaptureSessionCreate

from app.services.collector_service import CollectorService

from app.repositories.capture_session_repository import (
    CaptureSessionRepository,
)
from app.services.training_run_service import TrainingRunService


class CollectorCommandService:

    ALLOWED_COMMANDS = {
        "START_MONITORING",
        "STOP_MONITORING",
        "START_TRAINING",
        "STOP_TRAINING",
        "GET_STATUS",
    }

    START_COMMANDS = {
        "START_MONITORING",
        "START_TRAINING",
    }

    STOP_COMMANDS = {
        "STOP_MONITORING",
        "STOP_TRAINING",
    }

    def __init__(self, db: Session):
        self.db = db
        self.collector_repository = CollectorRepository(db)
        self.command_repository = CollectorCommandRepository(db)

    # --------------------------------------------------
    # Validation
    # --------------------------------------------------

    def _validate_command(
        self,
        command: str,
        payload: dict | None,
    ):
        if command not in self.ALLOWED_COMMANDS:
            raise ValueError(f"Commande inconnue : {command}")

        if payload is not None and not isinstance(payload, dict):
            raise ValueError("Le payload doit être un objet JSON.")

        payload = payload or {}

        if command in self.START_COMMANDS:
            interface_name = payload.get("interface_name")

            if not isinstance(interface_name, str) or not interface_name.strip():
                raise ValueError(
                    "Le champ interface_name est obligatoire "
                    "pour démarrer une capture."
                )

            # Normalisation du nom de l'interface
            payload["interface_name"] = interface_name.strip()

        elif payload:
            raise ValueError(
                f"La commande {command} ne nécessite aucun paramètre."
            )

        return payload or None

    def _validate_collector_state(
        self,
        collector_status: str,
        command: str,
    ):
        if command == "START_MONITORING":
            if collector_status not in {"IDLE", "STOPPED"}:
                raise ValueError(
                    "Le collector doit être IDLE ou STOPPED "
                    "pour démarrer une surveillance."
                )

        elif command == "START_TRAINING":
            if collector_status not in {"IDLE", "STOPPED"}:
                raise ValueError(
                    "Le collector doit être IDLE ou STOPPED "
                    "pour démarrer un entraînement."
                )

        elif command == "STOP_MONITORING":
            if collector_status != "MONITORING":
                raise ValueError(
                    "Le collector n'est pas en mode MONITORING."
                )

        elif command == "STOP_TRAINING":
            if collector_status != "TRAINING":
                raise ValueError(
                    "Le collector n'est pas en mode TRAINING."
                )


    def _apply_successful_command(
        self,
        collector_id: int,
        command: CollectorCommand,
        result: dict | None,
    ):
        result = dict(result or {})

        collector_service = CollectorService(self.db)

        # -----------------------------------------
        # START MONITORING / START TRAINING
        # -----------------------------------------

        if command.command in self.START_COMMANDS:

            mode = (
                "MONITORING"
                if command.command == "START_MONITORING"
                else "TRAINING"
            )

            interface_name = command.payload["interface_name"] if command.payload else "Tsa misy"

            session_data = CaptureSessionCreate(
                collector_id=collector_id,
                mode=mode,
                interface_name=interface_name,
            )

            session = collector_service.start_session(session_data)

            result["session_id"] = session.id
            result["mode"] = mode
            result["interface_name"] = interface_name
            # Créer une session d'apprentissage uniquement
            # lorsque la capture est en mode TRAINING.
            if mode == "TRAINING":

                training_service = TrainingRunService(self.db)

                training_run = training_service.create(
                    capture_session_id=session.id
                )

                result["training_run_id"] = training_run.id
                result["training_status"] = training_run.status

        # -----------------------------------------
        # STOP MONITORING / STOP TRAINING
        # -----------------------------------------

        elif command.command in self.STOP_COMMANDS:

            expected_mode = (
                "MONITORING"
                if command.command == "STOP_MONITORING"
                else "TRAINING"
            )

            session_repository = CaptureSessionRepository(self.db)

            active_session = session_repository.get_active_by_collector(
                collector_id
            )

            if active_session is None:
                raise ValueError(
                    "Aucune session active n'a été trouvée."
                )

            if active_session.mode != expected_mode:
                raise ValueError(
                    f"La session active n'est pas en mode {expected_mode}."
                )

            collector_service.stop_session(
                collector_id=collector_id,
                session_id=active_session.id,
            )
            # Finaliser la phase de collecte.
            if expected_mode == "TRAINING":

                training_service = TrainingRunService(self.db)

                training_run = training_service.get_by_capture_session(
                    active_session.id
                )

                if training_run is not None:
                    training_service.repository.update_status(
                        training_run,
                        status="READY",
                    )

                result["training_run_id"] = (
                    training_run.id if training_run else None
                )
                result["training_status"] = "READY"

            result["session_id"] = active_session.id
            result["mode"] = expected_mode

        # -----------------------------------------
        # GET STATUS
        # -----------------------------------------

        elif command.command == "GET_STATUS":

            collector_status = result.get("status")

            allowed_statuses = {
                "STOPPED",
                "IDLE",
                "MONITORING",
                "TRAINING",
                "ERROR",
            }

            if collector_status not in allowed_statuses:
                raise ValueError(
                    "Le résultat GET_STATUS doit contenir "
                    "un statut valide du collector."
                )

            current_interface = result.get("current_interface")

            if (
                current_interface is not None
                and not isinstance(current_interface, str)
            ):
                raise ValueError(
                    "current_interface doit être une chaîne ou null."
                )

            collector_service.heartbeat(
                collector_id=collector_id,
                status=collector_status,
                current_interface=current_interface,
            )

        return result

    # --------------------------------------------------
    # Create command
    # --------------------------------------------------

    def create_command(
        self,
        collector_id: int,
        command: str,
        payload: dict | None = None,
    ):
        collector = self.collector_repository.get_by_id(collector_id)

        if collector is None:
            raise LookupError("Collector introuvable.")

        payload = self._validate_command(command, payload)

        self._validate_collector_state(
            collector.status,
            command,
        )

        new_command = CollectorCommand(
            collector_id=collector_id,
            command=command,
            payload=payload,
            status="PENDING",
        )

        try:
            created_command = self.command_repository.create(new_command)
            self.db.commit()
            self.db.refresh(created_command)

            return created_command

        except Exception:
            self.db.rollback()
            raise

    # --------------------------------------------------
    # Get commands
    # --------------------------------------------------

    def get_commands(self, collector_id: int):
        collector = self.collector_repository.get_by_id(collector_id)

        if collector is None:
            raise LookupError("Collector introuvable.")

        return self.command_repository.get_all_by_collector(
            collector_id
        )

    # --------------------------------------------------
    # Claim pending commands
    # --------------------------------------------------

    def claim_pending_commands(
        self,
        collector_id: int,
        limit: int = 10,
    ):
        collector = self.collector_repository.get_by_id(collector_id)

        if collector is None:
            raise LookupError("Collector introuvable.")

        if not 1 <= limit <= 50:
            raise ValueError("La limite doit être comprise entre 1 et 50.")

        try:
            commands = self.command_repository.claim_pending(
                collector_id=collector_id,
                limit=limit,
            )

            # Important : valider la réservation avant de retourner
            # les commandes au collector.
            self.db.commit()

            return commands

        except Exception:
            self.db.rollback()
            raise

    # --------------------------------------------------
    # Complete command
    # --------------------------------------------------

    def complete_command(
        self,
        collector_id: int,
        command_id: int,
        status: str,
        result: dict | None = None,
        error_message: str | None = None,
    ):
        if status not in {"COMPLETED", "FAILED"}:
            raise ValueError(
                "Le statut final doit être COMPLETED ou FAILED."
            )

        if result is not None and not isinstance(result, dict):
            raise ValueError("Le résultat doit être un objet JSON.")

        if status == "FAILED" and not error_message:
            raise ValueError(
                "Un message d'erreur est obligatoire en cas d'échec."
            )

        if status == "COMPLETED" and error_message:
            raise ValueError(
                "Une commande réussie ne doit pas contenir d'erreur."
            )

        command = self.command_repository.get_by_id_for_collector(
            command_id=command_id,
            collector_id=collector_id,
        )

        if command is None:
            raise LookupError("Commande introuvable pour ce collector.")

        if command.status != "PROCESSING":
            raise ValueError(
                "Cette commande n'est pas en cours d'exécution."
            )

        try:
            final_result = result

            # Appliquer les effets métier uniquement si la commande réussit.
            if status == "COMPLETED":
                final_result = self._apply_successful_command(
                    collector_id=collector_id,
                    command=command,
                    result=result,
                )
            updated_command = self.command_repository.update_result(
                command=command,
                status=status,
                result=final_result,
                error_message=error_message,
            )

            self.db.commit()
            self.db.refresh(updated_command)

            return updated_command

        except Exception:
            self.db.rollback()
            raise
