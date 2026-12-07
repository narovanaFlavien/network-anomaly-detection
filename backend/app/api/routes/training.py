from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.training_run import TrainingRunResponse
from app.services.training_run_service import TrainingRunService


router = APIRouter(
    prefix="/training",
    tags=["Training"],
)


@router.get(
    "/",
    response_model=list[TrainingRunResponse],
)
def get_training_runs(
    db: Session = Depends(get_db),
):
    service = TrainingRunService(db)
    return service.get_all()


@router.get(
    "/{run_id}",
    response_model=TrainingRunResponse,
)
def get_training_run(
    run_id: int,
    db: Session = Depends(get_db),
):
    service = TrainingRunService(db)

    try:
        return service.get_by_id(run_id)

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )