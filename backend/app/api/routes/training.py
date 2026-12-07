from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.training_run import TrainingRunResponse
from app.services.training_run_service import TrainingRunService

from app.ml.training_service import TrainingService
from app.repositories.training_run_repository import (
    TrainingRunRepository,
)

from app.ml.evaluation_service import EvaluationService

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

@router.post("/{run_id}/train")
def train_custom_model(
    run_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    repository = TrainingRunRepository(db)

    run = repository.get_by_id(run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Session d'apprentissage introuvable.",
        )

    if run.status != "READY":
        raise HTTPException(
            status_code=409,
            detail="La session doit être au statut READY.",
        )

    try:
        repository.update_status(run, status="TRAINING")
        db.commit()

        raw_features = (
            request.app.state.extra_trees_service.raw_feature_names
        )

        service = TrainingService()
        result = service.train(
            run_id=run_id,
            raw_feature_names=raw_features,
        )

        repository.update_status(run, status="EVALUATING")
        db.commit()

        return {
            "message": "Entraînement terminé. Évaluation en attente.",
            **result,
        }

    except Exception as exc:
        db.rollback()

        run = repository.get_by_id(run_id)
        if run is not None:
            repository.update_status(
                run,
                status="FAILED",
                error_message=str(exc),
            )
            db.commit()

        raise HTTPException(
            status_code=500,
            detail=f"Échec de l'entraînement : {str(exc)}",
        )


@router.post("/{run_id}/evaluate")
def evaluate_custom_model(
    run_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    repository = TrainingRunRepository(db)

    run = repository.get_by_id(run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Session d'apprentissage introuvable.",
        )

    if run.status != "EVALUATING":
        raise HTTPException(
            status_code=409,
            detail="La session doit être au statut EVALUATING.",
        )

    try:
        raw_features = (
            request.app.state.extra_trees_service.raw_feature_names
        )

        service = EvaluationService()

        result = service.evaluate(
            run_id=run_id,
            raw_feature_names=raw_features,
        )

        # Enregistrer les métriques dans la base de données
        # Enregistrer les métriques
        run.metrics = result

        # Critères initiaux d'acceptation
        report = result["classification_report"]

        accepted = (
            result["f1_macro"] >= 0.90
            and report["NORMAL"]["recall"] >= 0.90
            and report["SSH"]["recall"] >= 0.90
            and report["PORT_SCAN"]["recall"] >= 0.90
        )

        if accepted:
            repository.update_status(
                run,
                status="COMPLETED",
                error_message=None,
            )
        else:
            repository.update_status(
                run,
                status="REJECTED",
                error_message="Les critères de performance du modèle ne sont pas atteints.",
            )

        db.commit()

        return {
            "message": "Évaluation terminée.",
            "accepted": accepted,
            "training_status": run.status,
            **result,
        }

    except Exception as exc:
        db.rollback()

        run = repository.get_by_id(run_id)

        if run is not None:
            repository.update_status(
                run,
                status="FAILED",
                error_message=str(exc),
            )
            db.commit()

        raise HTTPException(
            status_code=500,
            detail=f"Échec de l'évaluation : {str(exc)}",
        )
