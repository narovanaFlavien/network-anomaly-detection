
import logging
import time

from src.config import settings

from src.backend.backend_client import (
    BackendClient,
    BackendAPIError,
)

from src.commands.command_handler import CommandHandler

from src.capture.state_manager import (
    CollectorState,
    CollectorStateManager,
)

from src.capture.nfstream_service import NFStreamCaptureService
from src.processing.flow_handler import FlowHandler
from src.publisher.buffer import FlowBuffer
from src.publisher.http_publisher import HTTPFlowPublisher
from src.publisher.publisher_worker import PublisherWorker


# --------------------------------------------------
# CONFIGURATION DES LOGS
# --------------------------------------------------

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger("collector")        
 

# --------------------------------------------------
# BOUCLE PRINCIPALE
# --------------------------------------------------

def main():

    logger.info("========================================")
    logger.info("       NETWORK ANOMALY COLLECTOR")
    logger.info("========================================")

    logger.info("Collector ID : %s", settings.collector_db_id)
    logger.info("Backend URL  : %s", settings.backend_url)

    backend_client = None
    capture_service = None
    command_handler = None
    state_manager = None
    flow_handler = None
    flow_buffer = None
    publisher = None
    publisher_worker = None

    try:

        # ------------------------------------------
        # 1. INITIALISATION DU CLIENT BACKEND
        # ------------------------------------------

        backend_client = BackendClient(
            backend_url=settings.backend_url,
            collector_key=settings.collector_key,
            request_timeout=settings.request_timeout,
        )

        logger.info("BackendClient initialisé.")

        # ------------------------------------------
        # 2. INITIALISATION DU GESTIONNAIRE D'ÉTAT
        # ------------------------------------------

        state_manager = CollectorStateManager()

        logger.info(
            "Gestionnaire d'état initialisé : %s",
            state_manager.state.value,
        )

        # ------------------------------------------
        # INITIALISATION DU TRAITEMENT DES FLOWS
        # ------------------------------------------

        flow_handler = FlowHandler()

        flow_buffer = FlowBuffer(
            max_size=settings.buffer_max_size
        )

        logger.info("FlowHandler initialisé.")
        logger.info("FlowBuffer initialisé.")

        def handle_flow(flow):
            """
            Traite un flow NFStream et le place dans le buffer.
            """

            try:
                processed_flow = flow_handler.process(flow)

                accepted = flow_buffer.put(processed_flow)

                if accepted:
                    stats = flow_buffer.get_stats()

                    logger.info(
                        "Flow #%s ajouté au buffer (%s/%s).",
                        processed_flow["flow_sequence"],
                        stats["size"],
                        stats["max_size"],
                    )

                else:
                    logger.error(
                        "Flow #%s perdu : buffer plein.",
                        processed_flow["flow_sequence"],
                    )

            except Exception:
                logger.exception(
                    "Impossible de traiter le flow reçu par NFStream."
                )

        publisher = HTTPFlowPublisher(
            backend_url=settings.backend_url,
            collector_key=settings.collector_key,
            request_timeout=settings.request_timeout,
        )

        logger.info("HTTPFlowPublisher initialisé.")
        # ------------------------------------------
        # 3. INITIALISATION DU SERVICE NFSTREAM
        # ------------------------------------------

        capture_service = NFStreamCaptureService(
            state_manager=state_manager,
            on_flow=handle_flow,
        )

        logger.info("NFStreamCaptureService initialisé.")

        # ------------------------------------------
        # 4. INITIALISATION DU GESTIONNAIRE DE COMMANDES
        # ------------------------------------------

        # La variable sera affectée juste après.
        command_handler = None

        publisher_worker = PublisherWorker(
            publisher=publisher,
            buffer=flow_buffer,
            collector_id=settings.collector_db_id,
            session_id_provider=lambda: (
                command_handler.active_session_id
                if command_handler is not None
                else None
            ),
            batch_size=settings.batch_size,
            interval=1.0,
        )

        command_handler = CommandHandler(
            backend_client=backend_client,
            capture_service=capture_service,
            state_manager=state_manager,
            flow_handler=flow_handler,
            publisher_worker=publisher_worker,
        )

        # command_handler = CommandHandler(
        #     backend_client=backend_client,
        #     capture_service=capture_service,
        #     state_manager=state_manager,
        #     flow_handler=flow_handler,
        # )

        # logger.info("CommandHandler initialisé.")


        # publisher_worker = PublisherWorker(
        #     publisher=publisher,
        #     buffer=flow_buffer,
        #     collector_id=settings.collector_db_id,
        #     session_id_provider=lambda: command_handler.active_session_id,
        #     batch_size=settings.batch_size,
        #     interval=1.0,
        # )

        # publisher_worker.start()

        
        # ------------------------------------------
        # 5. PREMIER HEARTBEAT
        # ------------------------------------------

        backend_client.send_heartbeat(
            collector_id=settings.collector_db_id,
            status=state_manager.state.value,
            current_interface=None,
        )

        logger.info("Premier heartbeat envoyé au backend.")
        publisher_worker.start()
        logger.info("PublisherWorker initialisé.")
        # ------------------------------------------
        # 6. BOUCLE DE POLLING
        # ------------------------------------------

        logger.info("Le collecteur attend les commandes du backend.")

        while True:

            # 6.1 Actualisation de l'état du collecteur

            try:
                backend_client.send_heartbeat(
                    collector_id=settings.collector_db_id,
                    status=state_manager.state.value,
                    current_interface=command_handler.current_interface,
                )

            except BackendAPIError as exc:
                logger.error("Échec du heartbeat : %s", exc)

            # 6.2 Récupération des commandes

            try:
                commands = backend_client.get_pending_commands(limit=1)

                if not commands:
                    logger.debug("Aucune commande disponible.")

                else:
                    command_data = commands[0]

                    logger.info(
                        "Nouvelle commande reçue : #%s - %s",
                        command_data.get("id"),
                        command_data.get("command"),
                    )

                    # 6.3 Exécution de la commande

                    command_handler.handle(command_data)

            except BackendAPIError as exc:
                logger.error(
                    "Erreur de communication avec le backend : %s",
                    exc,
                )

            except Exception:
                logger.exception(
                    "Erreur inattendue dans la boucle de polling."
                )

            # 6.4 Attente avant le prochain polling

            time.sleep(settings.command_poll_interval)

    except KeyboardInterrupt:

        logger.warning("Interruption clavier reçue.")

    except Exception:

        logger.exception(
            "Une erreur est survenue pendant le démarrage du collector."
        )

    finally:

        # ------------------------------------------
        # 7. ARRÊT LOCAL DE NFSTREAM
        # ------------------------------------------

        if (
            capture_service is not None
            and state_manager is not None
            and state_manager.is_capturing()
        ):

            logger.warning(
                "Arrêt local de NFStream demandé..."
            )

            try:
                stopped = capture_service.stop(timeout=15)

                if stopped:
                    logger.info("Capture locale arrêtée.")

                else:
                    logger.error(
                        "L'arrêt de la capture n'a pas été confirmé."
                    )

            except Exception:
                logger.exception(
                    "Erreur pendant l'arrêt de NFStream."
                )
        # ------------------------------------------
        # ARRÊT DU PUBLISHER WORKER
        # ------------------------------------------

        if publisher_worker is not None:
            stopped = publisher_worker.stop(timeout=15)

            if stopped:
                logger.info("PublisherWorker arrêté.")
            else:
                logger.error(
                    "Le PublisherWorker n'a pas pu être arrêté."
                )


        # ------------------------------------------
        # FERMETURE DU PUBLISHER
        # ------------------------------------------

        if publisher is not None:
            publisher.close()


        # ------------------------------------------
        # 8. FERMETURE DU CLIENT HTTP
        # ------------------------------------------

        if backend_client is not None:
            backend_client.close()
            logger.info("Connexion HTTP fermée.")

        if state_manager is not None:
            logger.info(
                "État local final : %s",
                state_manager.state.value,
            )

        if flow_buffer is not None:
            logger.info(
                "Statistiques finales du buffer : %s",
                flow_buffer.get_stats(),
            )

        logger.info("Arrêt du collector terminé.")


# --------------------------------------------------
# POINT D'ENTRÉE
# --------------------------------------------------

if __name__ == "__main__":
    main()
