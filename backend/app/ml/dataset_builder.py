
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split


PROJECT_ROOT = Path(__file__).resolve().parents[2]

REFERENCE_DATASET = (
    PROJECT_ROOT / "data" / "reference" / "dataset_v1.csv"
)

TEST_SIZE = 0.20
RANDOM_STATE = 42

EXPECTED_ATTACKS = {"SSH", "PORT_SCAN"}


class DatasetBuilder:

    def prepare(
        self,
        run_id: int,
        normal_dataset_path: str,
        feature_names: list[str],
    ) -> dict:

        normal_path = Path(normal_dataset_path)

        if not normal_path.is_absolute():
            normal_path = PROJECT_ROOT / normal_path

        if not normal_path.exists():
            raise FileNotFoundError(
                f"Dataset NORMAL introuvable : {normal_path}"
            )

        if not REFERENCE_DATASET.exists():
            raise FileNotFoundError(
                f"Dataset de référence introuvable : "
                f"{REFERENCE_DATASET}"
            )

        # 1. Charger les datasets
        normal_df = pd.read_csv(normal_path, low_memory=False)
        reference_df = pd.read_csv(
            REFERENCE_DATASET,
            low_memory=False,
        )

        required_columns = set(feature_names + ["label"])

        for name, df in [
            ("normal.csv", normal_df),
            ("dataset_v1.csv", reference_df),
        ]:
            missing = required_columns - set(df.columns)

            if missing:
                raise ValueError(
                    f"Colonnes manquantes dans {name} : "
                    f"{sorted(missing)}"
                )

        # 2. Vérifier les labels
        normal_df["label"] = (
            normal_df["label"]
            .astype("string")
            .str.strip()
            .str.upper()
        )

        if normal_df["label"].isna().any():
            raise ValueError(
                "normal.csv contient des labels manquants."
            )

        if set(normal_df["label"].unique()) != {"NORMAL"}:
            raise ValueError(
                "normal.csv doit contenir uniquement NORMAL."
            )

        reference_df["label"] = (
            reference_df["label"]
            .astype("string")
            .str.strip()
            .str.upper()
        )

        # On ne conserve que SSH et PORT_SCAN.
        attacks_df = reference_df[
            reference_df["label"].isin(EXPECTED_ATTACKS)
        ].copy()

        if set(attacks_df["label"].unique()) != EXPECTED_ATTACKS:
            raise ValueError(
                "Le dataset de référence doit contenir "
                "SSH et PORT_SCAN."
            )

        # 3. Sélectionner les features communes
        columns = feature_names + ["label"]

        normal_df = normal_df[columns].copy()
        attacks_df = attacks_df[columns].copy()

        # 4. Nettoyer les features
        for df in [normal_df, attacks_df]:

            for feature in feature_names:
                df[feature] = pd.to_numeric(
                    df[feature],
                    errors="coerce",
                )

            df[feature_names] = df[feature_names].replace(
                [np.inf, -np.inf],
                np.nan,
            )

        # Supprimer les flows sans aucune feature exploitable.
        normal_df = normal_df[
            ~normal_df[feature_names].isna().all(axis=1)
        ]

        attacks_df = attacks_df[
            ~attacks_df[feature_names].isna().all(axis=1)
        ]

        # 5. Fusionner les datasets
        dataset = pd.concat(
            [normal_df, attacks_df],
            ignore_index=True,
        )

        initial_count = len(dataset)

        # Supprimer les doublons exacts.
        dataset = dataset.drop_duplicates(
            subset=columns,
            keep="first",
        ).reset_index(drop=True)

        duplicates_removed = initial_count - len(dataset)

        # Vérifier les classes
        class_counts = dataset["label"].value_counts()

        expected_classes = {"NORMAL", "SSH", "PORT_SCAN"}

        if set(class_counts.index) != expected_classes:
            raise ValueError(
                f"Répartition incorrecte : {class_counts.to_dict()}"
            )

        if class_counts.min() < 2:
            raise ValueError(
                "Chaque classe doit contenir au moins deux flows "
                "pour effectuer la séparation train/test."
            )

        # 6. Séparer les features et les labels
        X = dataset[feature_names]
        y = dataset["label"]

        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=TEST_SIZE,
            random_state=RANDOM_STATE,
            stratify=y,
        )

        # 7. Préparer le répertoire de sortie
        output_dir = (
            PROJECT_ROOT
            / "data"
            / "training"
            / f"run_{run_id:04d}"
            / "prepared"
        )

        output_dir.mkdir(parents=True, exist_ok=True)

        # 8. Sauvegarder le dataset fusionné
        dataset.to_csv(
            output_dir / "dataset.csv",
            index=False,
        )

        # Sauvegarder les données brutes séparées.
        train_raw = X_train.copy()
        train_raw["label"] = y_train

        test_raw = X_test.copy()
        test_raw["label"] = y_test

        train_raw.to_csv(
            output_dir / "train_raw.csv",
            index=False,
        )

        test_raw.to_csv(
            output_dir / "test_raw.csv",
            index=False,
        )

        # 9. Sauvegarder les métadonnées
        metadata = {
            "run_id": run_id,
            "number_of_features": len(feature_names),
            "total_flows": len(dataset),
            "duplicates_removed": duplicates_removed,
            "test_size": TEST_SIZE,
            "random_state": RANDOM_STATE,
            "class_distribution": {
                str(label): int(count)
                for label, count in class_counts.items()
            },
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            "train_distribution": {
                str(label): int(count)
                for label, count in y_train.value_counts().items()
            },
            "test_distribution": {
                str(label): int(count)
                for label, count in y_test.value_counts().items()
            },
        }

        with open(
            output_dir / "metadata.json",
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
            "output_dir": str(output_dir),
            "total_flows": len(dataset),
            "duplicates_removed": duplicates_removed,
            "class_distribution": metadata["class_distribution"],
            "train_samples": len(X_train),
            "test_samples": len(X_test),
        }
