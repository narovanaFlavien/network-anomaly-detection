
import logging
from collections import deque
from threading import Lock

logger = logging.getLogger(__name__)


class FlowBuffer:
    """
    Buffer FIFO thread-safe destiné à conserver
    temporairement les flows avant leur transmission.
    """

    def __init__(self, max_size: int = 1000):
        if max_size <= 0:
            raise ValueError("La capacité du buffer doit être positive.")

        self.max_size = max_size
        self._flows = deque()
        self._lock = Lock()
        self._dropped_count = 0

    def put(self, flow: dict) -> bool:
        """
        Ajoute un flow dans le buffer.

        Retourne False si le buffer est plein.
        Dans ce cas, le flow entrant est refusé.
        """

        if not isinstance(flow, dict):
            raise TypeError("Le flow doit être un dictionnaire.")

        with self._lock:
            if len(self._flows) >= self.max_size:
                self._dropped_count += 1

                logger.warning(
                    "Buffer plein : flow refusé. "
                    "Nombre total de flows refusés : %s",
                    self._dropped_count,
                )
                return False

            self._flows.append(flow)

            logger.debug(
                "Flow ajouté au buffer. Taille : %s/%s",
                len(self._flows),
                self.max_size,
            )

            return True

    def peek_batch(self, batch_size: int = 100) -> list:
        """
        Retourne les premiers flows sans les supprimer.

        Le publisher pourra les supprimer uniquement
        après confirmation de leur transmission.
        """

        if batch_size <= 0:
            raise ValueError("La taille du batch doit être positive.")

        with self._lock:
            return list(
                list(self._flows)[:batch_size]
            )

    def acknowledge(self, batch: list) -> bool:
        """
        Confirme la transmission d'un batch.

        Les flows sont supprimés uniquement si le batch
        correspond bien aux premiers éléments du buffer.

        Cette méthode suppose un seul publisher consommateur.
        """

        if not batch:
            return True

        with self._lock:
            if len(batch) > len(self._flows):
                return False

            for index, flow in enumerate(batch):
                if self._flows[index] is not flow:
                    logger.warning(
                        "Confirmation refusée : "
                        "le batch ne correspond pas au buffer."
                    )
                    return False

            for _ in batch:
                self._flows.popleft()

            logger.debug(
                "%s flow(s) confirmé(s). Taille restante : %s",
                len(batch),
                len(self._flows),
            )

            return True

    @property
    def size(self) -> int:
        with self._lock:
            return len(self._flows)

    @property
    def dropped_count(self) -> int:
        with self._lock:
            return self._dropped_count

    @property
    def is_empty(self) -> bool:
        return self.size == 0

    def get_stats(self) -> dict:
        with self._lock:
            return {
                "size": len(self._flows),
                "max_size": self.max_size,
                "dropped_count": self._dropped_count,
            }
