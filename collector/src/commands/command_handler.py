
import logging

from src.backend.backend_client import BackendClient
from src.capture.state_manager import (
    CollectorState,
    CollectorStateManager,
)
from src.capture.nfstream_service import NFStreamCaptureService
from src.interfaces.interface_service import get_network_interface
from src.processing.flow_handler import FlowHandler
from src.publisher.publisher_worker import PublisherWorker


logger = logging.getLogger(__name__)


class CommandExecutionError(Exception):
    """Erreur lors de l'exécution d'une commande."""


class CommandHandler:
    """
    Reçoit et exécute les commandes envoyées par le backend.
    """

    def __init__(
        self,
        backend_client: BackendClient,
        capture_service: NFStreamCaptureService,
        state_manager: CollectorStateManager,
        flow_handler: FlowHandler,
        publisher_worker: PublisherWorker,
    ):
        self.backend_client = backend_client
        self.capture_service = capture_service
        self.state_manager = state_manager
        self.flow_handler = flow_handler
        self.publisher_worker = publisher_worker

        self.current_interface = None
        self.active_session_id = None

    # --------------------------------------------------
    # POINT D'ENTRÉE
    # --------------------------------------------------

    def handle(self, command_data: dict) -> dict:
        """
        Analyse une commande et déclenche son exécution.

        command_data correspond à un élément retourné
        par BackendClient.get_pending_commands().
        """

        if not isinstance(command_data, dict):
            raise CommandExecutionError(
                "La commande reçue doit être un dictionnaire."
            )

        command_id = command_data.get("id")
        command_type = command_data.get("command")
        payload = command_data.get("payload") or {}

        if not isinstance(command_id, int) or command_id <= 0:
            raise CommandExecutionError("Identifiant de commande invalide.")

        if not isinstance(payload, dict):
            return self._report_failure(
                command_id,
                "Le payload de la commande doit être un objet JSON.",
            )

        logger.info(
            "Exécution de la commande #%d : %s",
            command_id,
            command_type,
        )

        try:
            if command_type == "START_MONITORING":
                result = self._start_capture(
                    payload,
                    CollectorState.MONITORING,
                )

            elif command_type == "START_TRAINING":
                result = self._start_capture(
                    payload,
                    CollectorState.TRAINING,
                )

            elif command_type == "STOP_MONITORING":
                result = self._stop_capture(
                    CollectorState.MONITORING,
                )

            elif command_type == "STOP_TRAINING":
                result = self._stop_capture(
                    CollectorState.TRAINING,
                )

            elif command_type == "GET_STATUS":
                result = self._get_status()

            else:
                raise CommandExecutionError(
                    f"Commande inconnue : {command_type}"
                )

        except Exception as exc:
            logger.exception(
                "Échec de la commande #%d (%s).",
                command_id,
                command_type,
            )

            return self._report_failure(command_id, str(exc))

        # Le résultat positif est envoyé uniquement
        # après l'exécution locale de la commande.
        response = self.backend_client.submit_command_result(
            command_id=command_id,
            status="COMPLETED",
            result=result,
        )

        # Le backend crée la session pendant le traitement
        # du résultat positif d'une commande START.
        if command_type in {
            "START_MONITORING",
            "START_TRAINING",
        }:
            backend_result = response.get("result") or {}
            session_id = backend_result.get("session_id")

            if session_id is None:
                logger.error(
                    "Le backend n'a pas retourné de session_id "
                    "pour la commande #%d.",
                    command_id,
                )
            else:
                self.active_session_id = session_id

                logger.info(
                    "Session de capture créée : %s",
                    session_id,
                )

        elif command_type in {
            "STOP_MONITORING",
            "STOP_TRAINING",
        }:
            self.active_session_id = None
            self.current_interface = None

        logger.info(
            "Commande #%d exécutée avec succès.",
            command_id,
        )

        return response

    # --------------------------------------------------
    # DÉMARRAGE DE CAPTURE
    # --------------------------------------------------

    def _start_capture(
        self,
        payload: dict,
        mode: CollectorState,
    ) -> dict:
        """
        Vérifie l'interface puis démarre NFStream.
        """

        interface_name = payload.get("interface_name")

        if not isinstance(interface_name, str) or not interface_name.strip():
            raise CommandExecutionError(
                "Le champ interface_name est obligatoire."
            )

        interface_name = interface_name.strip()

        # Recherche de l'interface réseau.
        interface = get_network_interface(interface_name)

        if not interface.scapy_valid:
            raise CommandExecutionError(
                f"L'interface {interface_name} n'est pas utilisable."
            )

        # Nouvelle capture : recommencer la séquence à 1.
        self.flow_handler.reset_sequence()

        # Démarrage réel de NFStream.
        self.capture_service.start(
            source=interface.capture_source,
            mode=mode,
        )

        self.current_interface = interface.name

        logger.info(
            "Capture démarrée sur %s en mode %s.",
            interface.name,
            mode.value,
        )

        return {
            "status": self.state_manager.state.value,
            "current_interface": self.current_interface,
        }

    # --------------------------------------------------
    # ARRÊT DE CAPTURE
    # --------------------------------------------------

    
    def _stop_capture(
        self,
        expected_mode: CollectorState,
    ) -> dict:
        """
        Arrête NFStream, vide le buffer puis prépare
        la confirmation d'arrêt au backend.
        """

        current_state = self.state_manager.state

        # Cas 1 : une capture est encore active.
        if current_state == expected_mode:

            stopped = self.capture_service.stop(timeout=15)

            if not stopped:
                raise CommandExecutionError(
                    "L'arrêt de NFStream n'a pas été confirmé."
                )

            if self.state_manager.state != CollectorState.IDLE:
                raise CommandExecutionError(
                    "NFStream s'est arrêté, mais le collecteur "
                    "n'est pas revenu à l'état IDLE."
                )

            logger.info("Capture arrêtée.")

        # Cas 2 : NFStream est déjà arrêté, mais une session
        # backend est toujours active. Cela peut arriver si
        # une précédente tentative de vidage a échoué.
        elif (
            current_state == CollectorState.IDLE
            and self.active_session_id is not None
        ):
            logger.warning(
                "La capture est déjà arrêtée. "
                "Nouvelle tentative de vidage du buffer."
            )

        else:
            raise CommandExecutionError(
                f"Impossible d'arrêter : état actuel "
                f"{current_state.value}, état attendu "
                f"{expected_mode.value}."
            )

        # Une session backend est indispensable pour publier.
        if self.active_session_id is None:
            raise CommandExecutionError(
                "Impossible de vider le buffer : "
                "aucune session backend active."
            )

        # Vidage complet du buffer avant la clôture
        # de la session côté backend.
        logger.info(
            "Vidage du buffer pour la session #%d...",
            self.active_session_id,
        )

        flushed = self.publisher_worker.flush(
            session_id=self.active_session_id,
            timeout=60.0,
        )

        if not flushed:
            raise CommandExecutionError(
                "Impossible de vider complètement le buffer. "
                "La session backend reste ouverte."
            )

        logger.info(
            "Tous les flows ont été transmis au backend."
        )

        return {
            "status": CollectorState.IDLE.value,
            "current_interface": None,
            "flows_flushed": True,
        }


    # --------------------------------------------------
    # ÉTAT DU COLLECTEUR
    # --------------------------------------------------

    def _get_status(self) -> dict:
        """
        Retourne l'état actuel du collecteur.
        """

        status = self.state_manager.state.value

        logger.info(
            "État actuel du collecteur : %s",
            status,
        )

        return {
            "status": status,
            "current_interface": self.current_interface,
        }

    # --------------------------------------------------
    # SIGNALER UN ÉCHEC AU BACKEND
    # --------------------------------------------------

    def _report_failure(
        self,
        command_id: int,
        error_message: str,
    ) -> dict:
        """
        Informe le backend qu'une commande a échoué.
        """

        logger.error(
            "Commande #%d échouée : %s",
            command_id,
            error_message,
        )

        return self.backend_client.submit_command_result(
            command_id=command_id,
            status="FAILED",
            error_message=error_message,
        )

    