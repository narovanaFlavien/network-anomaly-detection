
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.collector import Collector
from app.api.dependencies.collector_auth import (
    get_authenticated_collector,
)
from app.schemas.flow import FlowBatchRequest
from app.services.flow_service import FlowService

router = APIRouter(prefix="/collector", tags=["Flows"])


@router.post("/flows")
def receive_flows(
    data: FlowBatchRequest,
    db: Session = Depends(get_db),
    authenticated_collector: Collector = Depends(
        get_authenticated_collector
    ),
):
    # Vérifier que le lot appartient au collector authentifié.
    if data.collector_id != authenticated_collector.id:
        raise HTTPException(
            status_code=403,
            detail="Ce lot ne correspond pas au collector authentifié.",
        )
    service = FlowService(db)

    try:
        return service.ingest_batch(data)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
