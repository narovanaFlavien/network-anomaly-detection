
import logging

from enum import Enum
from threading import Lock


logger = logging.getLogger(__name__)


class CollectorState(str, Enum):
    STOPPED = "STOPPED"
    IDLE = "IDLE"
    MONITORING = "MONITORING"
    TRAINING = "TRAINING"
    ERROR = "ERROR"


class InvalidStateTransition(Exception):
    """Transition d'état non autorisée."""


class CollectorStateManager:
    """
    Gère l'état du collector et contrôle les transitions.
    """

    ALLOWED_TRANSITIONS = {
        CollectorState.STOPPED: {
            CollectorState.IDLE,
        },

        CollectorState.IDLE: {
            CollectorState.MONITORING,
            CollectorState.TRAINING,
            CollectorState.STOPPED,
            CollectorState.ERROR,
        },

        CollectorState.MONITORING: {
            CollectorState.IDLE,
            CollectorState.ERROR,
        },

        CollectorState.TRAINING: {
            CollectorState.IDLE,
            CollectorState.ERROR,
        },

        CollectorState.ERROR: {
            CollectorState.IDLE,
            CollectorState.STOPPED,
        },
    }

    def __init__(self):
        self._state = CollectorState.IDLE
        self._lock = Lock()

    @property
    def state(self) -> CollectorState:
        """
        Retourne l'état actuel du collector.
        """

        with self._lock:
            return self._state

    def transition_to(self, new_state: CollectorState) -> None:
        """
        Effectue une transition si elle est autorisée.
        """

        with self._lock:

            current_state = self._state

            if new_state == current_state:
                return

            allowed = self.ALLOWED_TRANSITIONS[current_state]

            if new_state not in allowed:
                raise InvalidStateTransition(
                    f"Transition interdite : "
                    f"{current_state.value} -> {new_state.value}"
                )

            self._state = new_state

        logger.info(
            "Changement d'état : %s -> %s",
            current_state.value,
            new_state.value
        )

    def is_capturing(self) -> bool:
        """
        Indique si une capture est actuellement active.
        """

        return self.state in {
            CollectorState.MONITORING,
            CollectorState.TRAINING,
        }
