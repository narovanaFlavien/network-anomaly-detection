
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import ExtraTreesClassifier


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CATEGORICAL_FEATURES = ["protocol", "ip_version"]
EXPECTED_CLASSES = {"NORMAL", "SSH", "PORT_SCAN"}

MODEL_PARAMS = {
    "n_estimators": 300,
    "criterion": "gini",
    "max_depth": None,
    "min_samples_split": 2,
    "min_samples_leaf": 1,
    "max_features": "sqrt",
    "class_weight": "balanced",
    "random_state": 42,
    "n_jobs": 1,
}


class TrainingService:

    def train(self, run_id: int, raw_feature_names: list[str]) -> dict:

        run_dir = (
            PROJECT_ROOT
            / "data"
            / "training"
            / f"run_{run_id:04d}"
            / "prepared"
        )

        train_path = run_dir / "train_raw.csv"
        test_path = run_dir / "test_raw.csv"

        if not train_path.exists() or not test_path.exists():
            raise FileNotFoundError(
                "Les fichiers train_raw.csv et test_raw.csv "
                "sont nécessaires."
            )

        # 1. Charger les données
        train_df = pd.read_csv(train_path)
        test_df = pd.read_csv(test_path)

        required_columns = set(raw_feature_names + ["label"])

        for filename, df in [
            ("train_raw.csv", train_df),
            ("test_raw.csv", test_df),
        ]:
            missing = required_columns - set(df.columns)

            if missing:
                raise ValueError(
                    f"Colonnes manquantes dans {filename} : "
                    f"{sorted(missing)}"
                )

        X_train = train_df[raw_feature_names].copy()
        X_test = test_df[raw_feature_names].copy()

        y_train = train_df["label"].astype(str)
        y_test = test_df["label"].astype(str)

        if set(y_train.unique()) != EXPECTED_CLASSES:
            raise ValueError("Classes incorrectes dans TRAIN.")

        if set(y_test.unique()) != EXPECTED_CLASSES:
            raise ValueError("Classes incorrectes dans TEST.")

        # 2. Préparer les features
        numerical_features = [
            name for name in raw_feature_names
            if name not in CATEGORICAL_FEATURES
        ]

        for column in CATEGORICAL_FEATURES:
            X_train[column] = (
                X_train[column]
                .astype("string")
                .astype(object)
                .where(X_train[column].notna(), np.nan)
            )
            X_test[column] = (
                X_test[column]
                .astype("string")
                .astype(object)
                .where(X_test[column].notna(), np.nan)
            )

        for column in numerical_features:
            X_train[column] = pd.to_numeric(
                X_train[column], errors="coerce"
            )
            X_test[column] = pd.to_numeric(
                X_test[column], errors="coerce"
            )

        X_train = X_train.replace([np.inf, -np.inf], np.nan)
        X_test = X_test.replace([np.inf, -np.inf], np.nan)

        empty_columns = [
            column for column in raw_feature_names
            if X_train[column].isna().all()
        ]

        if empty_columns:
            raise ValueError(
                f"Features entièrement vides dans TRAIN : "
                f"{empty_columns}"
            )

        # 3. Construire le préprocesseur
        numeric_pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="median"))
        ])

        categorical_pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            (
                "encoder",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=False,
                ),
            ),
        ])

        preprocessor = ColumnTransformer(
            transformers=[
                (
                    "numeric",
                    numeric_pipeline,
                    numerical_features,
                ),
                (
                    "categorical",
                    categorical_pipeline,
                    CATEGORICAL_FEATURES,
                ),
            ],
            remainder="drop",
            verbose_feature_names_out=False,
        )

        # Le préprocesseur apprend UNIQUEMENT sur TRAIN.
        X_train_transformed = preprocessor.fit_transform(X_train)

        # TEST utilise le préprocesseur déjà entraîné.
        X_test_transformed = preprocessor.transform(X_test)

        transformed_features = list(
            preprocessor.get_feature_names_out()
        )

        X_train_transformed = pd.DataFrame(
            X_train_transformed,
            columns=transformed_features,
        )

        X_test_transformed = pd.DataFrame(
            X_test_transformed,
            columns=transformed_features,
        )

        # 4. Entraîner Extra Trees
        model = ExtraTreesClassifier(**MODEL_PARAMS)

        start = time.perf_counter()
        model.fit(X_train_transformed, y_train)
        training_time = time.perf_counter() - start

        # 5. Sauvegarder les artefacts
        output_dir = (
            PROJECT_ROOT
            / "data"
            / "models"
            / "custom"
            / f"run_{run_id:04d}"
        )
        output_dir.mkdir(parents=True, exist_ok=True)

        joblib.dump(model, output_dir / "model.joblib")
        joblib.dump(
            preprocessor,
            output_dir / "preprocessor.joblib",
        )

        with open(
            output_dir / "feature_names.json",
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                transformed_features,
                file,
                indent=4,
                ensure_ascii=False,
            )

        metadata = {
            "model_name": "ExtraTreesClassifier",
            "run_id": run_id,
            "classes": [str(c) for c in model.classes_],
            "raw_features": raw_feature_names,
            "transformed_features": transformed_features,
            "model_parameters": MODEL_PARAMS,
            "training_time_seconds": training_time,
            "training_samples": len(X_train),
            "test_samples": len(X_test),
            "sklearn_version": sklearn.__version__,
            "evaluation_status": "PENDING",
        }

        with open(
            output_dir / "metrics.json",
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                metadata,
                file,
                indent=4,
                ensure_ascii=False,
            )

        return {
            "run_id": run_id,
            "artifact_dir": str(output_dir),
            "training_samples": len(X_train),
            "test_samples": len(X_test),
            "transformed_features": len(transformed_features),
            "training_time_seconds": round(training_time, 2),
            "classes": metadata["classes"],
        }
