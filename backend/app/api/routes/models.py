
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.training_run import TrainingRun
from app.repositories.ml_model_repository import MLModelRepository
from app.services.ml_model_service import MLModelService


router = APIRouter(
    prefix="/models",
    tags=["Models"],
)


@router.get("/")
def get_models(db: Session = Depends(get_db)):

    repository = MLModelRepository(db)
    models = repository.get_all()

    return [
        {
            "id": model.id,
            "name": model.name,
            "version": model.version,
            "algorithm": model.algorithm,
            "status": model.status,
            "is_default": model.is_default,
            "is_active": model.is_active,
            "artifact_path": model.artifact_path,
            "classes": model.classes,
            "metrics": model.metrics,
            "created_at": model.created_at,
            "activated_at": model.activated_at,
        }
        for model in models
    ]


@router.post("/from-training/{run_id}")
def register_training_model(
    run_id: int,
    db: Session = Depends(get_db),
):
    run = db.get(TrainingRun, run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Session d'apprentissage introuvable.",
        )

    if run.status not in {"COMPLETED", "REJECTED"}:
        raise HTTPException(
            status_code=409,
            detail="La session doit être évaluée avant l'enregistrement.",
        )

    try:
        service = MLModelService(db)

        model = service.register_training_model(
            run=run,
            accepted=(run.status == "COMPLETED"),
        )

        db.commit()
        db.refresh(model)

        return {
            "message": "Modèle enregistré avec succès.",
            "model_id": model.id,
            "name": model.name,
            "version": model.version,
            "status": model.status,
            "is_default": model.is_default,
            "is_active": model.is_active,
            "artifact_path": model.artifact_path,
        }

    except (FileNotFoundError, ValueError) as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc))

    except Exception:
        db.rollback()
        raise


@router.post("/{model_id}/activate")
def activate_model(
    model_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    repository = MLModelRepository(db)

    model = repository.get_by_id(model_id)

    if model is None:
        raise HTTPException(
            status_code=404,
            detail="Modèle introuvable.",
        )

    if model.status != "READY":
        raise HTTPException(
            status_code=409,
            detail="Ce modèle n'est pas prêt à être activé.",
        )

    registry = getattr(
        request.app.state,
        "model_registry",
        None,
    )

    if registry is None:
        raise HTTPException(
            status_code=503,
            detail="Registre des modèles indisponible.",
        )

    try:
        # 1. Charger et vérifier les artefacts sans toucher
        # au modèle actuellement utilisé.
        new_service = registry.prepare(model.artifact_path)

        # 2. Mettre à jour la base de données.
        repository.activate(model)
        db.commit()
        db.refresh(model)

        # 3. Remplacer le modèle actif en mémoire.
        registry.set_active(
            model_id=model.id,
            service=new_service,
        )

        # Compatibilité avec les routes d'entraînement
        request.app.state.extra_trees_service = new_service

        return {
            "message": "Modèle activé avec succès.",
            "model_id": model.id,
            "name": model.name,
            "version": model.version,
            "is_active": model.is_active,
            "activated_at": model.activated_at,
        }

    except (FileNotFoundError, ValueError) as exc:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    except Exception:
        db.rollback()
        raise
