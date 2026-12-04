
import logging

import requests


logger = logging.getLogger(__name__)


class BackendAPIError(Exception):
    """Erreur retournée par l'API du backend."""


class BackendClient:
    """
    Client HTTP responsable des communications entre
    le collecteur et le backend.
    """

    def __init__(
        self,
        backend_url: str,
        collector_key: str,
        request_timeout: int = 10,
    ):
        if not backend_url:
            raise ValueError("backend_url ne peut pas être vide.")

        if not collector_key:
            raise ValueError("collector_key ne peut pas être vide.")

        self.backend_url = backend_url.rstrip("/")
        self.collector_key = collector_key
        self.request_timeout = request_timeout

        # Évite de doubler /api/v1 si l'URL le contient déjà.
        if self.backend_url.endswith("/api/v1"):
            self.api_url = self.backend_url
        else:
            self.api_url = f"{self.backend_url}/api/v1"

        self.session = requests.Session()

        self.session.headers.update({
            "X-Collector-Key": self.collector_key,
            "Accept": "application/json",
        })

    def _request(self, method: str, endpoint: str, **kwargs):
        """
        Centralise les requêtes HTTP et la gestion des erreurs.
        """

        url = f"{self.api_url}/{endpoint.lstrip('/')}"

        try:
            response = self.session.request(
                method=method,
                url=url,
                timeout=self.request_timeout,
                **kwargs,
            )

            response.raise_for_status()

            return response.json()

        except requests.HTTPError as exc:
            response = exc.response

            try:
                error_detail = response.json()
            except ValueError:
                error_detail = response.text

            raise BackendAPIError(
                f"Erreur HTTP {response.status_code} : {error_detail}"
            ) from exc

        except requests.RequestException as exc:
            raise BackendAPIError(
                f"Impossible de communiquer avec le backend : {exc}"
            ) from exc

        except ValueError as exc:
            raise BackendAPIError(
                "Le backend a retourné une réponse JSON invalide."
            ) from exc

    def get_pending_commands(self, limit: int = 1) -> list[dict]:
        """
        Récupère les commandes en attente.

        Le backend les réserve et les passe à PROCESSING.
        """

        if not 1 <= limit <= 50:
            raise ValueError("limit doit être compris entre 1 et 50.")

        data = self._request(
            method="GET",
            endpoint="collector/commands",
            params={"limit": limit},
        )

        if not isinstance(data, list):
            raise BackendAPIError(
                "La réponse des commandes doit être une liste."
            )

        logger.info("%d commande(s) récupérée(s).", len(data))

        return data

    def submit_command_result(
        self,
        command_id: int,
        status: str,
        result: dict | None = None,
        error_message: str | None = None,
    ) -> dict:
        """
        Transmet le résultat d'exécution d'une commande au backend.
        """

        if command_id <= 0:
            raise ValueError("command_id doit être positif.")

        if status not in {"COMPLETED", "FAILED"}:
            raise ValueError(
                "status doit être COMPLETED ou FAILED."
            )

        if status == "FAILED" and not error_message:
            raise ValueError(
                "error_message est obligatoire en cas d'échec."
            )

        if status == "COMPLETED" and error_message:
            raise ValueError(
                "Une commande réussie ne doit pas contenir d'erreur."
            )

        if result is not None and not isinstance(result, dict):
            raise ValueError("result doit être un dictionnaire ou None.")

        payload = {
            "status": status,
            "result": result,
            "error_message": error_message,
        }

        data = self._request(
            method="POST",
            endpoint=f"collector/commands/{command_id}/result",
            json=payload,
        )

        logger.info(
            "Résultat de la commande %d transmis : %s",
            command_id,
            status,
        )

        return data

    
    def send_heartbeat(
        self,
        collector_id: int,
        status: str,
        current_interface: str | None = None,
    ) -> dict:
        """
        Informe le backend de l'état actuel du collecteur.
        """

        if collector_id <= 0:
            raise ValueError("collector_id doit être positif.")

        allowed_statuses = {
            "STOPPED",
            "IDLE",
            "MONITORING",
            "TRAINING",
            "ERROR",
        }

        if status not in allowed_statuses:
            raise ValueError(f"Statut invalide : {status}")

        payload = {
            "status": status,
            "current_interface": current_interface,
        }

        return self._request(
            method="POST",
            endpoint=f"collectors/{collector_id}/heartbeat",
            json=payload,
        )

    def close(self):
        """Ferme proprement la session HTTP."""

        self.session.close()
