
import logging
from threading import Event, Thread, Lock
from time import monotonic
from typing import Callable

from src.publisher.buffer import FlowBuffer
from src.publisher.http_publisher import HTTPFlowPublisher

logger = logging.getLogger(__name__)


class PublisherWorker:
    def __init__(
        self,
        publisher: HTTPFlowPublisher,
        buffer: FlowBuffer,
        collector_id: int,
        session_id_provider: Callable[[], int | None],
        batch_size: int = 100,
        interval: float = 1.0,
    ):
        if collector_id <= 0:
            raise ValueError("collector_id doit être positif.")

        if batch_size <= 0:
            raise ValueError("batch_size doit être positif.")

        if interval <= 0:
            raise ValueError("interval doit être positif.")

        self.publisher = publisher
        self.buffer = buffer
        self.collector_id = collector_id
        self.session_id_provider = session_id_provider
        self.batch_size = batch_size
        self.interval = interval

        self._stop_event = Event()
        self._thread = None
        self._waiting_logged = False
        # Empêche le Worker et flush() de consommer
        # simultanément les flows du buffer.
        self._publish_lock = Lock()

    def start(self):
        """
        Démarre le thread de publication.
        """

        if self._thread and self._thread.is_alive():
            logger.warning("Le publisher fonctionne déjà.")
            return

        self._stop_event.clear()

        self._thread = Thread(
            target=self._run,
            name="publisher-worker",
            daemon=False,
        )

        self._thread.start()

        logger.info("Publisher worker démarré.")

    def _run(self):
        """
        Boucle principale du publisher.

        Aucun flow n'est envoyé tant que le session_id
        n'est pas connu.
        """

        while not self._stop_event.is_set():

            try:
                if self.buffer.is_empty:
                    self._waiting_logged = False

                else:
                    session_id = self.session_id_provider()

                    if session_id is None:
                        if not self._waiting_logged:
                            logger.info(
                                "Publication suspendue : "
                                "en attente d'une session active."
                            )
                            self._waiting_logged = True

                    else:
                        self._waiting_logged = False

                        with self._publish_lock:
                            self.publisher.send_from_buffer(
                                buffer=self.buffer,
                                collector_id=self.collector_id,
                                capture_session_id=session_id,
                                batch_size=self.batch_size,
                            )

            except Exception:
                logger.exception(
                    "Erreur inattendue dans le publisher worker."
                )

            self._stop_event.wait(self.interval)

        logger.info("Publisher worker arrêté.")

    def stop(self, timeout: float = 15.0) -> bool:
        """
        Demande l'arrêt du Worker et attend sa terminaison.
        """

        self._stop_event.set()

        if self._thread is None:
            return True

        self._thread.join(timeout=timeout)

        if self._thread.is_alive():
            logger.warning(
                "Le publisher worker ne s'est pas arrêté "
                "dans le délai imparti."
            )
            return False

        return True


    def flush(
        self,
        session_id: int,
        timeout: float = 60.0,
    ) -> bool:
        """
        Vide intégralement le buffer en envoyant les flows
        au backend pour une session donnée.

        Retourne True si le buffer est vide.
        Retourne False si une publication échoue ou
        si le délai maximal est dépassé.
        """

        if session_id <= 0:
            raise ValueError("session_id doit être positif.")

        if timeout <= 0:
            raise ValueError("timeout doit être positif.")

        deadline = monotonic() + timeout

        logger.info(
            "Début du vidage du buffer pour la session #%d. "
            "Flows en attente : %d",
            session_id,
            self.buffer.size,
        )

        while not self.buffer.is_empty:

            remaining = deadline - monotonic()

            if remaining <= 0:
                logger.error(
                    "Délai dépassé pendant le vidage du buffer. "
                    "Flows restants : %d",
                    self.buffer.size,
                )
                return False

            # Attendre que le Worker termine une éventuelle
            # publication en cours.
            acquired = self._publish_lock.acquire(
                timeout=remaining
            )

            if not acquired:
                logger.error(
                    "Impossible d'obtenir le verrou de publication "
                    "avant expiration du délai."
                )
                return False

            try:
                # Le Worker a peut-être déjà vidé le buffer
                # pendant que nous attendions le verrou.
                if self.buffer.is_empty:
                    return True

                success = self.publisher.send_from_buffer(
                    buffer=self.buffer,
                    collector_id=self.collector_id,
                    capture_session_id=session_id,
                    batch_size=self.batch_size,
                )

            except Exception:
                logger.exception(
                    "Erreur pendant le vidage du buffer."
                )
                return False

            finally:
                self._publish_lock.release()

            # Une publication échouée signifie que le buffer
            # n'a pas été intégralement transmis.
            if not success:
                logger.error(
                    "Échec de publication. "
                    "Flows encore présents : %d",
                    self.buffer.size,
                )
                return False

        logger.info(
            "Buffer entièrement vidé pour la session #%d.",
            session_id,
        )

        return True
