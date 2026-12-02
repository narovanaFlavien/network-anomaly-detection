
import logging
import time

from src.config import settings

from src.interfaces.interface_service import get_network_interfaces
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
# SELECTION DE L'INTERFACE RESEAU
# --------------------------------------------------

def select_network_interface():
    """Affiche les interfaces disponibles et demande un choix."""

    interfaces = get_network_interfaces()

    # On conserve uniquement les interfaces utilisables.
    available_interfaces = [
        interface
        for interface in interfaces
        if interface.scapy_valid and interface.capture_source
    ]

    if not available_interfaces:
        raise RuntimeError(
            "Aucune interface réseau utilisable n'a été trouvée."
        )

    print("\n========== INTERFACES RESEAU ==========\n")

    for index, interface in enumerate(available_interfaces):
        print(f"[{index}] {interface.name}")
        print(f"    Description : {interface.description}")
        print(f"    IPv4        : {interface.ipv4}")
        print(f"    MAC         : {interface.mac}")
        print()

    while True:
        try:
            choice = int(input("Choisissez une interface : "))

            if 0 <= choice < len(available_interfaces):
                selected = available_interfaces[choice]

                logger.info(
                    "Interface sélectionnée : %s",
                    selected.name,
                )

                return selected

            print("Choix invalide. Réessayez.")

        except ValueError:
            print("Veuillez saisir un nombre valide.")


# --------------------------------------------------
# FONCTION DE TRAITEMENT DES FLOWS
# --------------------------------------------------

def create_flow_handler(flow_handler, flow_buffer):
    """
    Crée le callback appelé par NFStream
    pour chaque flow capturé.
    """

    def handle_flow(flow):
        try:
            # 1. Extraction et enrichissement du flow
            processed_flow = flow_handler.process(flow)

            # 2. Ajout dans le buffer
            added = flow_buffer.put(processed_flow)

            if added:
                logger.debug(
                    "Flow ajouté au buffer. Taille actuelle : %d",
                    flow_buffer.size,
                )
            else:
                logger.warning(
                    "Flow refusé : buffer plein !"
                )

        except Exception:
            logger.exception(
                "Erreur pendant le traitement d'un flow."
            )

    return handle_flow


# --------------------------------------------------
# FONCTION PRINCIPALE
# --------------------------------------------------

def main():

    logger.info("========================================")
    logger.info("        NETWORK ANOMALY COLLECTOR")
    logger.info("========================================")

    logger.info("Collector ID : %s", settings.collector_id)
    logger.info("Backend URL  : %s", settings.backend_url)

    # Variables nécessaires à l'arrêt propre
    capture_service = None
    publisher_worker = None
    publisher = None

    capture_started = False
    worker_started = False

    try:

        # ------------------------------------------
        # 1. SELECTION DE L'INTERFACE
        # ------------------------------------------

        selected_interface = select_network_interface()

        logger.info(
            "Source de capture : %s",
            selected_interface.capture_source,
        )

        # ------------------------------------------
        # 2. INITIALISATION DES COMPOSANTS
        # ------------------------------------------

        state_manager = CollectorStateManager()

        flow_handler = FlowHandler(
            # Contien la méthode process() Transforme un NFlow en dict et ajoute ses métadonnées.
            collector_id=settings.collector_id
        )

        flow_buffer = FlowBuffer(
            # put(), peek_batch(), acknowledge()
            max_size=settings.buffer_max_size
        )

        logger.info("Gestionnaire d'état initialisé.")
        logger.info("FlowHandler initialisé.")
        logger.info("Buffer initialisé.")

        # ------------------------------------------
        # 3. INITIALISATION DU PUBLISHER HTTP
        # ------------------------------------------

        publisher = HTTPFlowPublisher(
            # publish_batch(), send_from_buffer()
            backend_url=settings.backend_url,
            request_timeout=settings.request_timeout,
            max_retries=3,
            initial_delay=1.0,
        )

        publisher_worker = PublisherWorker(
            publisher=publisher,
            buffer=flow_buffer,
            batch_size=settings.batch_size,
            interval=1.0,
        )

        # ------------------------------------------
        # 4. INITIALISATION DU CALLBACK
        # ------------------------------------------

        handle_flow = create_flow_handler(
            flow_handler,
            flow_buffer,
        )

        # ------------------------------------------
        # 5. INITIALISATION DU SERVICE NFSTREAM
        # ------------------------------------------

        capture_service = NFStreamCaptureService(
            state_manager=state_manager,
            on_flow=handle_flow,
        )

        # ------------------------------------------
        # 6. DEMARRAGE DU PUBLISHER
        # ------------------------------------------

        publisher_worker.start()
        worker_started = True

        logger.info("Publisher worker démarré.")

        # ------------------------------------------
        # 7. DEMARRAGE DE LA CAPTURE
        # ------------------------------------------

        capture_service.start(
            selected_interface.capture_source,
            CollectorState.MONITORING,
        )

        capture_started = True

        logger.info("Capture démarrée.")
        logger.info("État actuel : %s", state_manager.state.value)

        print("\n========================================")
        print(" COLLECTOR EN FONCTIONNEMENT")
        print("========================================")
        print(f"Interface : {selected_interface.name}")
        print(f"État      : {state_manager.state.value}")
        print("\nAppuyez sur Entrée pour arrêter...")
        
        input()

    except KeyboardInterrupt:
        logger.warning(
            "Interruption clavier reçue."
        )

    except Exception:
        logger.exception(
            "Une erreur est survenue dans le collector."
        )

    finally:

        # ------------------------------------------
        # 8. ARRET DE LA CAPTURE
        # ------------------------------------------

        if capture_started and capture_service is not None:

            logger.info("Arrêt de la capture demandé...")

            try:
                stopped = capture_service.stop(timeout=15)

                if stopped:
                    logger.info("Capture arrêtée correctement.")
                else:
                    logger.warning(
                        "La capture n'a pas confirmé son arrêt."
                    )

            except Exception:
                logger.exception(
                    "Erreur pendant l'arrêt de la capture."
                )

        # ------------------------------------------
        # 9. VIDAGE DU BUFFER
        # ------------------------------------------

        if worker_started and publisher_worker is not None:

            logger.info(
                "Attente de l'envoi des flows restants..."
            )

            # Le publisher continue de fonctionner pendant
            # cette période afin de vider le buffer.
            flush_timeout = 20
            deadline = time.monotonic() + flush_timeout

            while (
                not flow_buffer.is_empty
                and time.monotonic() < deadline
            ):
                time.sleep(0.2)

            if flow_buffer.is_empty:
                logger.info(
                    "Tous les flows ont été envoyés."
                )
            else:
                logger.warning(
                    "Certains flows restent dans le buffer : %s",
                    flow_buffer.get_stats(),
                )

        # ------------------------------------------
        # 10. ARRET DU PUBLISHER
        # ------------------------------------------

        if worker_started and publisher_worker is not None:

            logger.info("Arrêt du publisher worker...")

            try:
                stopped = publisher_worker.stop(timeout=35)

                if stopped:
                    logger.info("Publisher worker arrêté.")
                else:
                    logger.warning(
                        "Le publisher worker n'a pas confirmé son arrêt."
                    )

            except Exception:
                logger.exception(
                    "Erreur pendant l'arrêt du publisher."
                )

        # ------------------------------------------
        # 11. FERMETURE DE LA SESSION HTTP
        # ------------------------------------------

        if publisher is not None:
            publisher.close()

        # ------------------------------------------
        # 12. STATISTIQUES FINALES
        # ------------------------------------------

        if "flow_buffer" in locals():

            logger.info("========== STATISTIQUES FINALES ==========")

            logger.info(
                "Buffer : %s",
                flow_buffer.get_stats(),
            )

        if "state_manager" in locals():

            logger.info(
                "État final : %s",
                state_manager.state.value,
            )

        logger.info("Arrêt du collector terminé.")


# --------------------------------------------------
# POINT D'ENTREE
# --------------------------------------------------

if __name__ == "__main__":
    main()
