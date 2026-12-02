
import logging
from threading import Event, Thread

from src.publisher.buffer import FlowBuffer
from src.publisher.http_publisher import HTTPFlowPublisher

logger = logging.getLogger(__name__)


class PublisherWorker:
    def __init__(
        self,
        publisher: HTTPFlowPublisher,
        buffer: FlowBuffer,
        batch_size: int = 100,
        interval: float = 1.0,
    ):
        self.publisher = publisher
        self.buffer = buffer
        self.batch_size = batch_size
        self.interval = interval

        self._stop_event = Event()
        self._thread = None

    def start(self):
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
        while not self._stop_event.is_set():
            try:
                if not self.buffer.is_empty:
                    self.publisher.send_from_buffer(
                        self.buffer,
                        batch_size=self.batch_size,
                    )

            except Exception:
                logger.exception(
                    "Erreur inattendue dans le publisher worker."
                )

            self._stop_event.wait(self.interval)

        logger.info("Publisher worker arrêté.")

    def stop(self, timeout: float = 15.0) -> bool:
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
