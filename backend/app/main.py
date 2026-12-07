
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.core.config import settings
from app.api.router import api_router

from app.ml.model_loader import load_extra_trees_model
from app.ml.extra_trees_service import ExtraTreesService


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Chargement du modèle Extra Trees...")

    # Charger les artefacts
    bundle = load_extra_trees_model()

    # Initialiser le service de prédiction
    app.state.extra_trees_service = ExtraTreesService(
        bundle=bundle,
        confidence_threshold=settings.ML_CONFIDENCE_THRESHOLD,
    )

    logger.info(
        "Extra Trees prêt. Seuil de confiance : %.2f",
        settings.ML_CONFIDENCE_THRESHOLD,
    )

    yield

    # Nettoyage à l'arrêt
    logger.info("Arrêt du backend.")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="API for network anomaly detection",
    lifespan=lifespan,
)

app.include_router(
    api_router,
    prefix=settings.API_V1_PREFIX,
)
