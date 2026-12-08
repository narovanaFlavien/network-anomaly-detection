
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.capture_session import CaptureSessionCreate
from app.services.collector_service import CollectorService
from app.api.dependencies.collector_auth import (
    get_authenticated_collector,
)
from app.models.collector import Collector

from app.schemas.collector import (
    CollectorHeartbeat,
    CollectorPublicResponse,
)

router = APIRouter(prefix="/collectors", tags=["Collectors"])


@router.get("/", response_model=list[CollectorPublicResponse])
def get_collectors(db: Session = Depends(get_db)):
    service = CollectorService(db)
    return service.get_all_collectors()


@router.get("/{collector_id}", response_model=CollectorPublicResponse,)
def get_collector(
    collector_id: int,
    db: Session = Depends(get_db),
):
    service = CollectorService(db)

    try:
        return service.get_collector(collector_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{collector_id}/heartbeat")
def collector_heartbeat(
    collector_id: int,
    data: CollectorHeartbeat,
    db: Session = Depends(get_db),
    authenticated_collector: Collector = Depends(
        get_authenticated_collector
    ),
):
    # Vérifier que le collector authentifié correspond
    # à celui indiqué dans l'URL.
    if authenticated_collector.id != collector_id:
        raise HTTPException(
            status_code=403,
            detail="Vous ne pouvez pas modifier l'état d'un autre collector.",
        )
    service = CollectorService(db)

    try:
        return service.heartbeat(
            collector_id=collector_id,
            status=data.status,
            current_interface=data.current_interface,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{collector_id}/sessions")
def start_capture_session(
    collector_id: int,
    data: CaptureSessionCreate,
    db: Session = Depends(get_db),
):
    if data.collector_id != collector_id:
        raise HTTPException(
            status_code=400,
            detail="Le collector_id du corps ne correspond pas à celui de l'URL.",
        )

    service = CollectorService(db)

    try:
        return service.start_session(data)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{collector_id}/sessions")
def get_collector_sessions(
    collector_id: int,
    db: Session = Depends(get_db),
):
    service = CollectorService(db)

    try:
        return service.get_sessions(collector_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{collector_id}/sessions/{session_id}/stop")
def stop_capture_session(
    collector_id: int,
    session_id: int,
    db: Session = Depends(get_db),
):
    service = CollectorService(db)

    try:
        return service.stop_session(
            collector_id=collector_id,
            session_id=session_id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
