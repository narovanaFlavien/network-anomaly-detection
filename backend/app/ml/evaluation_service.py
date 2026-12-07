
# app/ml/evaluation_service.py

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

EXPECTED_CLASSES = ["NORMAL", "SSH", "PORT_SCAN"]
CATEGORICAL_FEATURES = ["protocol", "ip_version"]


class EvaluationService:

    def evaluate(self, run_id: int, raw_feature_names: list[str]) -> dict:

        base_dir = (
            PROJECT_ROOT
            / "data"
            / "models"
            / "custom"
            / f"run_{run_id:04d}"
        )

        test_path = (
            PROJECT_ROOT
            / "data"
            / "training"
            / f"run_{run_id:04d}"
            / "prepared"
            / "test_raw.csv"
        )

        model_path = base_dir / "model.joblib"
        preprocessor_path = base_dir / "preprocessor.joblib"

        # 1. Vérifier les fichiers nécessaires
        required_files = [
            test_path,
            model_path,
            preprocessor_path,
            base_dir / "feature_names.json",
        ]

        for path in required_files:
            if not path.exists():
                raise FileNotFoundError(
                    f"Fichier nécessaire à l'évaluation introuvable : {path}"
                )

        # 2. Charger le modèle et le préprocesseur
        model = joblib.load(model_path)
        preprocessor = joblib.load(preprocessor_path)

        with open(
            base_dir / "feature_names.json",
            "r",
            encoding="utf-8",
        ) as file:
            transformed_features = json.load(file)

        # 3. Charger les données de test
        test_df = pd.read_csv(test_path)

        required_columns = set(raw_feature_names + ["label"])
        missing_columns = required_columns - set(test_df.columns)

        if missing_columns:
            raise ValueError(
                f"Colonnes manquantes dans TEST : {sorted(missing_columns)}"
            )

        X_test = test_df[raw_feature_names].copy()
        y_test = test_df["label"].astype(str)

        if set(y_test.unique()) != set(EXPECTED_CLASSES):
            raise ValueError(
                "Le jeu de test ne contient pas exactement "
                "les trois classes attendues."
            )

        # 4. Appliquer exactement le même nettoyage qu'à l'entraînement
        numerical_features = [
            name for name in raw_feature_names
            if name not in CATEGORICAL_FEATURES
        ]

        for column in CATEGORICAL_FEATURES:
            X_test[column] = (
                X_test[column]
                .astype("string")
                .astype(object)
                .where(X_test[column].notna(), np.nan)
            )

        for column in numerical_features:
            X_test[column] = pd.to_numeric(
                X_test[column],
                errors="coerce",
            )

        X_test = X_test.replace([np.inf, -np.inf], np.nan)

        # Le préprocesseur est déjà ajusté : on utilise transform(),
        # jamais fit_transform() sur les données de test.
        X_transformed = preprocessor.transform(X_test)

        X_transformed = pd.DataFrame(
            X_transformed,
            columns=transformed_features,
        )

        # 5. Effectuer les prédictions
        y_pred = model.predict(X_transformed)
        probabilities = model.predict_proba(X_transformed)

        confidence = probabilities.max(axis=1)

        # 6. Calculer les métriques
        accuracy = accuracy_score(y_test, y_pred)

        precision_macro = precision_score(
            y_test,
            y_pred,
            labels=EXPECTED_CLASSES,
            average="macro",
            zero_division=0,
        )

        recall_macro = recall_score(
            y_test,
            y_pred,
            labels=EXPECTED_CLASSES,
            average="macro",
            zero_division=0,
        )

        f1_macro = f1_score(
            y_test,
            y_pred,
            labels=EXPECTED_CLASSES,
            average="macro",
            zero_division=0,
        )

        f1_weighted = f1_score(
            y_test,
            y_pred,
            labels=EXPECTED_CLASSES,
            average="weighted",
            zero_division=0,
        )

        report = classification_report(
            y_test,
            y_pred,
            labels=EXPECTED_CLASSES,
            output_dict=True,
            zero_division=0,
        )

        matrix = confusion_matrix(
            y_test,
            y_pred,
            labels=EXPECTED_CLASSES,
        )

        # 7. Préparer les résultats détaillés
        output_dir = base_dir / "evaluation"
        output_dir.mkdir(parents=True, exist_ok=True)

        confusion_df = pd.DataFrame(
            matrix,
            index=EXPECTED_CLASSES,
            columns=EXPECTED_CLASSES,
        )
        confusion_df.index.name = "Actual"
        confusion_df.to_csv(output_dir / "confusion_matrix.csv")

        predictions_df = pd.DataFrame({
            "actual": y_test.reset_index(drop=True),
            "predicted": pd.Series(y_pred),
            "confidence": confidence,
        })
        predictions_df.to_csv(
            output_dir / "test_predictions.csv",
            index=False,
        )

        importance_df = pd.DataFrame({
            "feature": transformed_features,
            "importance": model.feature_importances_,
        }).sort_values(
            by="importance",
            ascending=False,
        )

        importance_df.to_csv(
            output_dir / "feature_importance.csv",
            index=False,
        )

        # 8. Construire le rapport JSON
        metrics = {
            "run_id": run_id,
            "evaluation_status": "COMPLETED",
            "test_samples": len(y_test),
            "accuracy": float(accuracy),
            "precision_macro": float(precision_macro),
            "recall_macro": float(recall_macro),
            "f1_macro": float(f1_macro),
            "f1_weighted": float(f1_weighted),
            "classification_report": report,
            "confusion_matrix": {
                "labels": EXPECTED_CLASSES,
                "values": matrix.tolist(),
            },
            "classes": EXPECTED_CLASSES,
        }

        with open(
            output_dir / "metrics.json",
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                metrics,
                file,
                indent=4,
                ensure_ascii=False,
            )

        # Ajouter les résultats d'évaluation aux métadonnées du modèle
        metadata_path = base_dir / "metrics.json"

        with open(metadata_path, "r", encoding="utf-8") as file:
            metadata = json.load(file)

        metadata["evaluation"] = metrics
        metadata["evaluation_status"] = "COMPLETED"

        with open(metadata_path, "w", encoding="utf-8") as file:
            json.dump(
                metadata,
                file,
                indent=4,
                ensure_ascii=False,
            )

        return {
            "run_id": run_id,
            "test_samples": len(y_test),
            "accuracy": round(float(accuracy), 4),
            "precision_macro": round(float(precision_macro), 4),
            "recall_macro": round(float(recall_macro), 4),
            "f1_macro": round(float(f1_macro), 4),
            "f1_weighted": round(float(f1_weighted), 4),
            "classification_report": report,
            "confusion_matrix": {
                "labels": EXPECTED_CLASSES,
                "values": matrix.tolist(),
            },
            "artifact_dir": str(output_dir),
        }
