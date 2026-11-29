
import logging

from src.config import settings


def setup_logging() -> None:
    """
    Initialise le système de journalisation.
    """

    logging.basicConfig(
        level=getattr(logging, settings.log_level),

        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),

        datefmt="%Y-%m-%d %H:%M:%S"
    )


def main() -> None:
    """
    Point d'entrée principal du collector.
    """

    setup_logging()

    logger = logging.getLogger("collector")

    logger.info("Initialisation du collector...")

    logger.info("Collector ID : %s", settings.collector_id)

    logger.info("Backend URL : %s", settings.backend_url)

    logger.info("Configuration chargée avec succès.")

    logger.info("État initial : IDLE")

    logger.info("Le collector est prêt.")


if __name__ == "__main__":
    main()
