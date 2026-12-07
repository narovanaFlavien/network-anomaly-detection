from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.training_run import TrainingRunResponse
from app.services.training_run_service import TrainingRunService

from fastapi import Request
from app.ml.dataset_builder import DatasetBuilder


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


@router.post("/{run_id}/prepare")
def prepare_training_dataset(
    run_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    service = TrainingRunService(db)

    try:
        run = service.get_by_id(run_id)

        if run.status != "READY":
            raise HTTPException(
                status_code=409,
                detail="La session doit être au statut READY.",
            )

        if not run.dataset_path:
            raise HTTPException(
                status_code=400,
                detail="Aucun dataset NORMAL disponible.",
            )

        # Récupérer les 46 features utilisées par Extra Trees.
        feature_names = (
            request.app.state.extra_trees_service.raw_feature_names
        )

        builder = DatasetBuilder()

        return builder.prepare(
            run_id=run.id,
            normal_dataset_path=run.dataset_path,
            feature_names=feature_names,
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
