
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


def load_extra_trees_model() -> ModelBundle:
    """
    Charge Extra Trees et son préprocesseur.
    Vérifie la cohérence des caractéristiques.
    """

    artifacts_dir = (
        Path(__file__).resolve().parent
        / "artifacts"
        / "extra_trees_v1"
    )

    model_path = artifacts_dir / "model.joblib"
    preprocessor_path = artifacts_dir / "preprocessor.joblib"
    features_path = artifacts_dir / "feature_names.json"
    metrics_path = artifacts_dir / "metrics.json"

    # Vérifier la présence des fichiers
    required_files = [
        model_path,
        preprocessor_path,
        features_path,
        metrics_path,
    ]

    for path in required_files:
        if not path.exists():
            raise FileNotFoundError(
                f"Fichier du modèle introuvable : {path}"
            )

    # Charger les artefacts
    model = joblib.load(model_path)
    preprocessor = joblib.load(preprocessor_path)

    with open(features_path, "r", encoding="utf-8") as file:
        transformed_features = json.load(file)

    with open(metrics_path, "r", encoding="utf-8") as file:
        metrics = json.load(file)

    # Récupérer les caractéristiques brutes attendues
    if not hasattr(preprocessor, "feature_names_in_"):
        raise ValueError(
            "Le préprocesseur ne contient pas "
            "les noms des caractéristiques d'entrée."
        )

    raw_features = list(preprocessor.feature_names_in_)

    # Vérifier les caractéristiques après transformation
    actual_transformed_features = list(
        preprocessor.get_feature_names_out()
    )

    if actual_transformed_features != transformed_features:
        raise ValueError(
            "Les caractéristiques transformées ne correspondent "
            "pas aux métadonnées du modèle."
        )

    # Vérifier la dimension attendue par Extra Trees
    if model.n_features_in_ != len(transformed_features):
        raise ValueError(
            "Le nombre de caractéristiques attendu par "
            "Extra Trees est incorrect."
        )

    classes = [str(value) for value in model.classes_]

    if set(classes) != {"NORMAL", "SSH", "PORT_SCAN"}:
        raise ValueError(
            f"Classes inattendues dans le modèle : {classes}"
        )

    print("Extra Trees chargé avec succès.")
    print(f"Features brutes : {len(raw_features)}")
    print(f"Features transformées : {len(transformed_features)}")
    print(f"Classes : {classes}")

    return ModelBundle(
        model=model,
        preprocessor=preprocessor,
        raw_feature_names=raw_features,
        transformed_feature_names=transformed_features,
        classes=classes,
        metrics=metrics,
    )
