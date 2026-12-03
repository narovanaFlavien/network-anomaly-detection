
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.dependencies.collector_auth import (
    get_authenticated_collector,
)
from app.models.collector import Collector

from app.schemas.collector_command import (
    CollectorCommandCreate,
    CollectorCommandResult,
    CollectorCommandResponse,
)

from app.services.collector_command_service import (
    CollectorCommandService,
)


router = APIRouter(tags=["Collector Commands"])


# ==================================================
# FRONTEND : CREATE COMMAND
# ==================================================

@router.post(
    "/collectors/{collector_id}/commands",
    response_model=CollectorCommandResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_command(
    collector_id: int,
    data: CollectorCommandCreate,
    db: Session = Depends(get_db),
):
    service = CollectorCommandService(db)

    try:
        return service.create_command(
            collector_id=collector_id,
            command=data.command,
            payload=data.payload,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


# ==================================================
# FRONTEND : GET COMMAND HISTORY
# ==================================================

@router.get(
    "/collectors/{collector_id}/commands",
    response_model=list[CollectorCommandResponse],
)
def get_collector_commands(
    collector_id: int,
    db: Session = Depends(get_db),
):
    service = CollectorCommandService(db)

    try:
        return service.get_commands(collector_id)

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


# ==================================================
# COLLECTOR : CLAIM PENDING COMMANDS
# ==================================================

@router.get(
    "/collector/commands",
    response_model=list[CollectorCommandResponse],
)
def get_pending_commands(
    limit: int = Query(default=10, ge=1, le=50),
    collector: Collector = Depends(get_authenticated_collector),
    db: Session = Depends(get_db),
):
    service = CollectorCommandService(db)

    try:
        return service.claim_pending_commands(
            collector_id=collector.id,
            limit=limit,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


# ==================================================
# COLLECTOR : SEND COMMAND EXECUTION RESULT
# ==================================================

@router.post(
    "/collector/commands/{command_id}/result",
    response_model=CollectorCommandResponse,
)
def submit_command_result(
    command_id: int,
    data: CollectorCommandResult,
    collector: Collector = Depends(get_authenticated_collector),
    db: Session = Depends(get_db),
):
    service = CollectorCommandService(db)

    try:
        return service.complete_command(
            collector_id=collector.id,
            command_id=command_id,
            status=data.status,
            result=data.result,
            error_message=data.error_message,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )
