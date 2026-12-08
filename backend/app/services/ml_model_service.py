
import json
from pathlib import Path

import joblib
from sqlalchemy.orm import Session

from app.models.ml_model import MLModel
from app.models.training_run import TrainingRun
from app.repositories.ml_model_repository import MLModelRepository


BACKEND_ROOT = Path(__file__).resolve().parents[2]


class MLModelService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = MLModelRepository(db)

    def register_training_model(
        self,
        run: TrainingRun,
        accepted: bool,
    ) -> MLModel:

        # Éviter de créer deux modèles pour le même entraînement
        if run.model_id is not None:
            existing = self.repository.get_by_id(run.model_id)

            if existing is not None:
                return existing

            raise ValueError(
                "Le modèle associé à cette session est introuvable."
            )

        if run.status not in {"COMPLETED", "REJECTED"}:
            raise ValueError(
                "La session doit être évaluée avant "
                "l'enregistrement du modèle."
            )

        artifact_dir = (
            BACKEND_ROOT
            / "data"
            / "models"
            / "custom"
            / f"run_{run.id:04d}"
        )

        model_path = artifact_dir / "model.joblib"
        preprocessor_path = artifact_dir / "preprocessor.joblib"
        features_path = artifact_dir / "feature_names.json"

        required_files = [
            model_path,
            preprocessor_path,
            features_path,
        ]

        for path in required_files:
            if not path.is_file():
                raise FileNotFoundError(
                    f"Artefact introuvable : {path}"
                )

        # Charger les artefacts pour récupérer leurs métadonnées
        model = joblib.load(model_path)
        preprocessor = joblib.load(preprocessor_path)

        with open(features_path, "r", encoding="utf-8") as file:
            transformed_features = json.load(file)

        raw_features = list(preprocessor.feature_names_in_)
        classes = [str(value) for value in model.classes_]

        if model.n_features_in_ != len(transformed_features):
            raise ValueError(
                "Incohérence entre le modèle et ses features transformées."
            )

        if set(classes) != {"NORMAL", "SSH", "PORT_SCAN"}:
            raise ValueError(
                f"Classes incorrectes : {classes}"
            )

        # Chemin relatif à la racine du backend
        relative_artifact_path = (
            Path("data")
            / "models"
            / "custom"
            / f"run_{run.id:04d}"
        )

        ml_model = MLModel(
            name="Extra Trees - Modèle personnalisé",
            version=f"custom-{run.id:04d}",
            algorithm="EXTRA_TREES",
            status="READY" if accepted else "REJECTED",
            artifact_path=relative_artifact_path.as_posix(),
            classes=classes,
            feature_names=raw_features,
            metrics=run.metrics,
            is_default=False,
            is_active=False,
        )

        self.repository.create(ml_model)

        # Associer le modèle à son entraînement
        run.model_id = ml_model.id

        self.db.flush()

        return ml_model
