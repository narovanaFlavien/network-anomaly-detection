from fastapi import FastAPI

from app.core.config import settings
from app.api.router import api_router


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="API for network anomaly detection"
)

app.include_router(
    api_router,
    prefix=settings.API_V1_PREFIX
)