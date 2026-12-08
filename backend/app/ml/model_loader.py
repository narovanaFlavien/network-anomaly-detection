
import json
from dataclasses import dataclass
from pathlib import Path

import joblib


@dataclass
class ModelBundle:
    model: object
    preprocessor: object
    raw_feature_names: list[str]
    transformed_feature_names: list[str]
    classes: list[str]
    metrics: dict


# Racine du backend : dossier qui contient app/
BACKEND_ROOT = Path(__file__).resolve().parents[2]


def load_model_bundle(artifact_path: str) -> ModelBundle:
    """
    Charge un modèle à partir de son chemin d'artefacts
    enregistré dans la base de données.
    """

    artifacts_dir = (BACKEND_ROOT / artifact_path).resolve()

    # Empêcher un chemin d'artefacts de sortir du backend
    if not artifacts_dir.is_relative_to(BACKEND_ROOT.resolve()):
        raise ValueError("Chemin d'artefacts invalide.")

    model_path = artifacts_dir / "model.joblib"
    preprocessor_path = artifacts_dir / "preprocessor.joblib"
    features_path = artifacts_dir / "feature_names.json"
    metrics_path = artifacts_dir / "metrics.json"

    required_files = [
        model_path,
        preprocessor_path,
        features_path,
        metrics_path,
    ]

    for path in required_files:
        if not path.is_file():
            raise FileNotFoundError(
                f"Fichier du modèle introuvable : {path}"
            )

    model = joblib.load(model_path)
    preprocessor = joblib.load(preprocessor_path)

    with open(features_path, "r", encoding="utf-8") as file:
        transformed_features = json.load(file)

    with open(metrics_path, "r", encoding="utf-8") as file:
        metrics = json.load(file)

    if not hasattr(preprocessor, "feature_names_in_"):
        raise ValueError(
            "Le préprocesseur ne contient pas les features brutes."
        )

    raw_features = list(preprocessor.feature_names_in_)

    actual_features = list(preprocessor.get_feature_names_out())

    if actual_features != transformed_features:
        raise ValueError(
            "Les features transformées ne correspondent pas "
            "aux métadonnées du modèle."
        )

    if model.n_features_in_ != len(transformed_features):
        raise ValueError(
            "Nombre de features attendu par le modèle incorrect."
        )

    classes = [str(value) for value in model.classes_]

    if set(classes) != {"NORMAL", "SSH", "PORT_SCAN"}:
        raise ValueError(f"Classes inattendues : {classes}")

    return ModelBundle(
        model=model,
        preprocessor=preprocessor,
        raw_feature_names=raw_features,
        transformed_feature_names=transformed_features,
        classes=classes,
        metrics=metrics,
    )


def load_extra_trees_model() -> ModelBundle:
    """
    Compatibilité avec l'ancien chargement du modèle par défaut.
    """

    return load_model_bundle(
        "app/ml/artifacts/extra_trees_v1"
    )

