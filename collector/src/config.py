
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


# Chemin absolu vers le dossier collector/
BASE_DIR = Path(__file__).resolve().parents[1]

# Chargement du fichier .env
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """
    Configuration centralisée du collector.
    """

    collector_db_id: int
    collector_key: str
    backend_url: str

    request_timeout: int
    command_poll_interval: int

    batch_size: int
    buffer_max_size: int

    log_level: str


def load_settings() -> Settings:
    """
    Charge les paramètres depuis les variables d'environnement.
    """

    settings = Settings(
        collector_db_id=int(
            os.getenv("COLLECTOR_DB_ID", "1")
        ),

        collector_key=os.getenv(
            "COLLECTOR_KEY", ""
        ),

        backend_url=os.getenv(
            "BACKEND_URL",
            "http://127.0.0.1:8000"
        ).rstrip("/"),

        request_timeout=int(
            os.getenv("REQUEST_TIMEOUT", "10")
        ),

        command_poll_interval=int(
            os.getenv("COMMAND_POLL_INTERVAL", "3")
        ),

        batch_size=int(
            os.getenv("BATCH_SIZE", "100")
        ),

        buffer_max_size=int(
            os.getenv("BUFFER_MAX_SIZE", "1000")
        ),

        log_level=os.getenv(
            "LOG_LEVEL",
            "INFO"
        ).upper()
    )
     # Vérifications
    if settings.collector_db_id <= 0:
        raise ValueError(
            "COLLECTOR_DB_ID doit être un entier strictement positif."
        )

    if not settings.collector_key.strip():
        raise ValueError("COLLECTOR_KEY ne peut pas être vide.")

    if not settings.backend_url.startswith(("http://", "https://")):
        raise ValueError("BACKEND_URL doit commencer par http:// ou https://.")

    if settings.request_timeout <= 0:
        raise ValueError("REQUEST_TIMEOUT doit être supérieur à zéro.")

    if settings.command_poll_interval <= 0:
        raise ValueError("COMMAND_POLL_INTERVAL doit être supérieur à zéro.")

    if settings.batch_size <= 0:
        raise ValueError("BATCH_SIZE doit être supérieur à zéro.")

    if settings.buffer_max_size <= 0:
        raise ValueError("BUFFER_MAX_SIZE doit être supérieur à zéro.")

    if settings.log_level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        raise ValueError("LOG_LEVEL invalide.")

    return settings


# Instance globale de configuration
settings = load_settings()
