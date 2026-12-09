
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
)
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.collector import Collector

from app.api.dependencies.collector_auth import (
    get_authenticated_collector,
)

from app.schemas.flow import FlowBatchRequest
from app.services.flow_service import FlowService


router = APIRouter(
    prefix="/collector",
    tags=["Flows"],
)


@router.post("/flows")
async def receive_flows(
    data: FlowBatchRequest,
    request: Request,
    db: Session = Depends(get_db),
    authenticated_collector: Collector = Depends(
        get_authenticated_collector
    ),
):
    # Vérifier que le lot appartient au collector authentifié
    if data.collector_id != authenticated_collector.id:
        raise HTTPException(
            status_code=403,
            detail="Ce lot ne correspond pas au collector authentifié.",
        )

    # Récupérer le service ML chargé au démarrage de FastAPI
    registry = getattr(
        request.app.state,
        "model_registry",
        None,
    )

    if registry is None:
        raise HTTPException(
            status_code=503,
            detail="Le registre des modèles est indisponible.",
        )

    try:
        ml_service, active_model_id = registry.get_active()

    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        )

    if ml_service is None:
        raise HTTPException(
            status_code=503,
            detail="Le service Extra Trees est indisponible.",
        )

    service = FlowService(
        db=db,
        ml_service=ml_service,
        active_model_id=active_model_id,
    )

    try:
        result = service.ingest_batch(data)

        # Récupérer les alertes créées pendant le traitement.
        created_alerts = result.pop("_created_alerts", [])

        # Diffuser uniquement les alertes déjà enregistrées.
        manager = request.app.state.alert_ws_manager

        for alert_data in created_alerts:
            await manager.broadcast({
                "type": "alert.created",
                "data": alert_data,
            })

        return result

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        )
