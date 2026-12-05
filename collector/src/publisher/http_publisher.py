
import logging
import time

import requests

from src.publisher.buffer import FlowBuffer

logger = logging.getLogger(__name__)


class HTTPFlowPublisher:
    def __init__(
        self,
        backend_url: str,
        collector_key: str,
        request_timeout: int = 10,
        max_retries: int = 3,
        initial_delay: float = 1.0,
    ):
        if not collector_key.strip():
            raise ValueError("La clé du collector ne peut pas être vide.")
        
        self.endpoint = (
            f"{backend_url.rstrip('/')}/api/v1/collector/flows"
        )

        self.request_timeout = request_timeout
        self.max_retries = max_retries
        self.initial_delay = initial_delay

        self.session = requests.Session()

        # Authentification auprès du backend
        self.session.headers.update({
            "X-Collector-Key": collector_key,
            "Accept": "application/json",
        })


    def publish_batch(
            self,
            batch: list,
            collector_id: int,
            capture_session_id: int,
        ) -> bool:
        """
        Envoie un lot de flows au backend.

        Retourne True si le backend accepte la requête,
        False si toutes les tentatives échouent.
        """

        if not batch:
            return True

        if collector_id <= 0 or capture_session_id <= 0:
            raise ValueError(
                "Les identifiants du collector et de la session "
                "doivent être strictement positifs."
            )

        payload = {
            "collector_id": collector_id,
            "capture_session_id": capture_session_id,
            "flows": batch,
        }

        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.post(
                    self.endpoint,
                    json=payload,
                    timeout=self.request_timeout,
                )

                response.raise_for_status()

                logger.info(
                    "Lot envoyé avec succès : %d flows "
                    "(collector=%d, session=%d)",
                    len(batch),
                    collector_id,
                    capture_session_id,
                )

                return True

            except requests.HTTPError as exc:
                status_code = exc.response.status_code

                # Une erreur 4xx indique généralement
                # un problème dans la requête.
                if 400 <= status_code < 500:
                    logger.error(
                        "Erreur HTTP client (%d) : %s",
                        status_code,
                        exc,
                    )
                    return False

                logger.warning(
                    "Erreur HTTP serveur (%d), tentative %d/%d",
                    status_code,
                    attempt,
                    self.max_retries,
                )

            except requests.RequestException as exc:
                logger.warning(
                    "Erreur de communication : %s "
                    "(tentative %d/%d)",
                    exc,
                    attempt,
                    self.max_retries,
                )

            if attempt < self.max_retries:
                delay = self.initial_delay * (2 ** (attempt - 1))

                logger.info(
                    "Nouvelle tentative dans %.1f seconde(s)...",
                    delay,
                )

                time.sleep(delay)

        logger.error(
            "Échec définitif de l'envoi du lot."
        )

        return False

    def send_from_buffer(
        self,
        buffer: FlowBuffer,
        collector_id: int,
        capture_session_id: int,
        batch_size: int = 100,

    ) -> bool:
        """
        Récupère un lot, l'envoie et le supprime
        du buffer uniquement après succès.
        """

        batch = buffer.peek_batch(batch_size)

        if not batch:
            logger.debug("Aucun flow à envoyer.")
            return True

        success = self.publish_batch(
            batch=batch,
            collector_id=collector_id,
            capture_session_id=capture_session_id,
        )

        if not success:
            logger.warning(
                "Le lot reste dans le buffer : %d flows",
                len(batch),
            )
            return False

        acknowledged = buffer.acknowledge(batch)

        if not acknowledged:
            logger.error(
                "Le lot a été envoyé mais n'a pas pu "
                "être confirmé dans le buffer."
            )
            return False

        logger.info(
            "Lot confirmé et supprimé du buffer : %d flows",
            len(batch),
        )

        return True

    def close(self):
        self.session.close()
        logger.info("Session HTTP du Publisher fermée.")
