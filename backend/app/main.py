
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from app.api.websocket.manager import AlertConnectionManager

from app.core.config import settings
from app.api.router import api_router

from app.ml.model_loader import load_extra_trees_model
from app.ml.extra_trees_service import ExtraTreesService

from app.db.session import SessionLocal
from app.repositories.ml_model_repository import MLModelRepository
from app.ml.model_registry import ModelRegistry

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Initialisation du registre des modèles...")

    db = SessionLocal()

    try:
        repository = MLModelRepository(db)

        active_model = repository.get_active()

        if active_model is None:
            raise RuntimeError(
                "Aucun modèle actif dans la base de données."
            )

        registry = ModelRegistry(
            confidence_threshold=settings.ML_CONFIDENCE_THRESHOLD
        )

        service = registry.prepare(active_model.artifact_path)

        registry.set_active(
            model_id=active_model.id,
            service=service,
        )

        app.state.model_registry = registry

        # Compatibilité avec les routes d'entraînement existantes
        app.state.extra_trees_service = service

        logger.info(
            "Modèle actif chargé : %s (ID=%s)",
            active_model.name,
            active_model.id,
        )

    finally:
        db.close()

    yield

    logger.info("Arrêt du backend.")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="API for network anomaly detection",
    lifespan=lifespan,
)

app.state.alert_ws_manager = AlertConnectionManager()

app.include_router(
    api_router,
    prefix=settings.API_V1_PREFIX,
)
