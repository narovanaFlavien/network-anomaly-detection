from fastapi import APIRouter

from app.api.routes import health
from app.api.routes import collectors
from app.api.routes import alerts
from app.api.routes import flows
from app.api.routes import collector_commands
from app.api.routes import training
from app.api.routes import models

from app.api.websocket import alerts as alerts_websocket

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(collectors.router, tags=["Collectors"])
api_router.include_router(alerts.router, tags=["Alerts"])
api_router.include_router(flows.router, tags=["Flows"])
api_router.include_router(collector_commands.router, tags=["Collector Commands"])
api_router.include_router(training.router, tags=["Training"])
api_router.include_router(models.router)
api_router.include_router(alerts_websocket.router)