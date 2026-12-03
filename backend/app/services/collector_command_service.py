
from sqlalchemy.orm import Session

from app.models.collector_command import CollectorCommand
from app.repositories.collector_repository import CollectorRepository
from app.repositories.collector_command_repository import (
    CollectorCommandRepository,
)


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
            updated_command = self.command_repository.update_result(
                command=command,
                status=status,
                result=result,
                error_message=error_message,
            )

            self.db.commit()
            self.db.refresh(updated_command)

            return updated_command

        except Exception:
            self.db.rollback()
            raise
