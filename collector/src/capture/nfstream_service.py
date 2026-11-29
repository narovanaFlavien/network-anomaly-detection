
import logging

from threading import Thread, Event
from typing import Callable, Optional

from nfstream import NFStreamer

from src.capture.state_manager import (
    CollectorState,
    CollectorStateManager,
)


logger = logging.getLogger(__name__)


class CaptureAlreadyRunningError(Exception):
    """Une capture est déjà active."""


class NFStreamCaptureService:
    """
    Gère le cycle de vie d'une capture NFStream.
    """

    def __init__(
        self,
        state_manager: CollectorStateManager,
        on_flow: Optional[Callable] = None,
        idle_timeout: int = 10,
        active_timeout: int = 60,
    ):

        self.state_manager = state_manager

        self.on_flow = on_flow or self._default_flow_handler
        self.idle_timeout = idle_timeout
        self.active_timeout = active_timeout

        self._thread = None

        self._stop_event = Event()

        self._source = None

    @staticmethod
    def _default_flow_handler(flow) -> None:
        """
        Traitement provisoire d'un flow.
        """

        logger.info(
            "Flow capturé : id=%s, src=%s, dst=%s",
            flow.id,
            flow.src_ip,
            flow.dst_ip
        )

    def start(
        self,
        source: str,
        mode: CollectorState = CollectorState.MONITORING,
    ) -> None:
        """
        Démarre une capture NFStream.
        """

        if mode not in {
            CollectorState.MONITORING,
            CollectorState.TRAINING,
        }:
            raise ValueError("Mode de capture invalide.")

        if not source:
            raise ValueError("La source de capture est obligatoire.")

        if self._thread is not None and self._thread.is_alive():
            raise CaptureAlreadyRunningError(
                "Une capture est déjà en cours."
            )

        if self.state_manager.state != CollectorState.IDLE:
            raise CaptureAlreadyRunningError(
                "Le collector doit être en état IDLE pour démarrer."
            )

        self._source = source

        self._stop_event.clear()

        self.state_manager.transition_to(mode)

        self._thread = Thread(
            target=self._capture_loop,
            name="nfstream-capture",
            daemon=True,
        )

        try:
            self._thread.start()

            logger.info(
                "Capture demandée sur %s en mode %s.",
                source,
                mode.value
            )

        except Exception:
            self.state_manager.transition_to(
                CollectorState.ERROR
            )

            logger.exception("Impossible de démarrer le thread de capture.")

            raise

    def _capture_loop(self) -> None:
        """
        Boucle exécutée dans le thread de capture.
        """

        try:
            logger.info(
                "Initialisation de NFStream sur %s.",
                self._source
            )

            streamer = NFStreamer(
                source=self._source,
                n_meters=1,
                idle_timeout=self.idle_timeout,
                active_timeout=self.active_timeout,
                statistical_analysis=True,
            )

            logger.info("NFStream initialisé.")

            for flow in streamer:

                if self._stop_event.is_set():
                    logger.info("Demande d'arrêt reçue.")
                    break

                self.on_flow(flow)

        except Exception:

            logger.exception("Erreur pendant la capture NFStream.")

            self.state_manager.transition_to(
                CollectorState.ERROR
            )

            return

        finally:

            if self.state_manager.state in {
                CollectorState.MONITORING,
                CollectorState.TRAINING,
            }:

                self.state_manager.transition_to(
                    CollectorState.IDLE
                )

            logger.info("Fin du traitement de capture.")

    def stop(self, timeout: float = 5.0) -> bool:
        """
        Demande l'arrêt de la capture.

        Retourne True si le thread s'est arrêté.
        Retourne False si l'arrêt n'a pas été confirmé.
        """

        if self._thread is None or not self._thread.is_alive():
            return False

        if not self.state_manager.is_capturing():
            return False

        logger.info("Demande d'arrêt de la capture...")

        self._stop_event.set()

        self._thread.join(timeout=timeout)

        if self._thread.is_alive():

            logger.warning(
                "L'arrêt n'est pas encore confirmé. "
                "Le thread attend probablement un flow."
            )

            return False

        return True
