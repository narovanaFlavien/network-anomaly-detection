
# ============================================================
# PREPARE_DATASET.PY
# Phase 3 - Préparation des données pour Extra Trees
# ============================================================

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder


# ============================================================
# 1. CONFIGURATION
# ============================================================


PROJECT_DIR = Path(__file__).resolve().parents[1]

INPUT_CSV = PROJECT_DIR / 'datasets' / 'processed' / 'dataset_v1.csv'

OUTPUT_DIR = PROJECT_DIR / 'datasets' / 'processed' / 'splits'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TEST_SIZE = 0.20
RANDOM_STATE = 42

EXPECTED_LABELS = {
    'NORMAL',
    'SSH',
    'PORT_SCAN'
}


# ============================================================
# 2. DÉFINITION DES FEATURES
# ============================================================

FEATURES_V1 = [
    "protocol",
    "ip_version",
    "dst_port",

    "bidirectional_duration_ms",
    "src2dst_duration_ms",
    "dst2src_duration_ms",

    "bidirectional_packets",
    "src2dst_packets",
    "dst2src_packets",
    "bidirectional_bytes",
    "src2dst_bytes",
    "dst2src_bytes",

    "bidirectional_min_ps",
    "bidirectional_mean_ps",
    "bidirectional_stddev_ps",
    "bidirectional_max_ps",

    "src2dst_min_ps",
    "src2dst_mean_ps",
    "src2dst_stddev_ps",
    "src2dst_max_ps",

    "dst2src_min_ps",
    "dst2src_mean_ps",
    "dst2src_stddev_ps",
    "dst2src_max_ps",

    "bidirectional_min_piat_ms",
    "bidirectional_mean_piat_ms",
    "bidirectional_stddev_piat_ms",
    "bidirectional_max_piat_ms",

    "src2dst_min_piat_ms",
    "src2dst_mean_piat_ms",
    "src2dst_stddev_piat_ms",
    "src2dst_max_piat_ms",

    "dst2src_min_piat_ms",
    "dst2src_mean_piat_ms",
    "dst2src_stddev_piat_ms",
    "dst2src_max_piat_ms",

    "src2dst_syn_packets",
    "src2dst_ack_packets",
    "src2dst_rst_packets",
    "src2dst_fin_packets",
    "src2dst_psh_packets",

    "dst2src_syn_packets",
    "dst2src_ack_packets",
    "dst2src_rst_packets",
    "dst2src_fin_packets",
    "dst2src_psh_packets",
]

CATEGORICAL_FEATURES = [
    "protocol",
    "ip_version",
]

NUMERICAL_FEATURES = [
    feature
    for feature in FEATURES_V1
    if feature not in CATEGORICAL_FEATURES
]


# ============================================================
# 3. CHARGEMENT ET VALIDATION
# ============================================================

print("\n[1/6] Chargement du dataset...")

if not INPUT_CSV.exists():
    raise FileNotFoundError(
        f"Dataset introuvable : {INPUT_CSV}"
    )

df = pd.read_csv(INPUT_CSV, low_memory=False)

print(f"Nombre de flows : {len(df)}")
print(f"Nombre de colonnes : {len(df.columns)}")

required_columns = set(FEATURES_V1 + ["label"])

missing_columns = required_columns - set(df.columns)

if missing_columns:
    raise ValueError(
        f"Colonnes manquantes : {sorted(missing_columns)}"
    )

# Vérifier les labels
df["label"] = (
    df["label"]
    .astype("string")
    .str.strip()
    .str.upper()
)

if df["label"].isna().any():
    raise ValueError(
        "Certains flows ne possèdent pas de label."
    )

actual_labels = set(df["label"].unique())

if actual_labels != EXPECTED_LABELS:
    raise ValueError(
        f"Labels incorrects. Attendus : {EXPECTED_LABELS}, "
        f"trouvés : {actual_labels}"
    )

print("\nRépartition initiale :")
print(df["label"].value_counts())


# ============================================================
# 4. PRÉPARATION DES FEATURES
# ============================================================

print("\n[2/6] Préparation des features...")

X = df[FEATURES_V1].copy()
y = df["label"].copy()

# Les features catégorielles sont converties en chaînes.
# Les valeurs manquantes restent manquantes.
for col in CATEGORICAL_FEATURES:
    X[col] = (
        X[col]
        .astype("string")
        .astype(object)
        .where(X[col].notna(), np.nan)
    )

# Les autres features doivent être numériques.
for col in NUMERICAL_FEATURES:
    X[col] = pd.to_numeric(
        X[col],
        errors="coerce"
    )

# Remplacer les valeurs infinies par NaN
X = X.replace([np.inf, -np.inf], np.nan)

# Détecter les colonnes entièrement vides
empty_columns = X.columns[X.isna().all()].tolist()

if empty_columns:
    raise ValueError(
        "Ces features ne contiennent aucune valeur exploitable : "
        f"{empty_columns}"
    )

# Détecter les lignes sans aucune feature exploitable
empty_rows = X.isna().all(axis=1)

if empty_rows.any():
    raise ValueError(
        f"{empty_rows.sum()} flows ne possèdent aucune feature "
        "exploitable. Vérifie ces lignes avant de continuer."
    )

print(f"Features catégorielles : {CATEGORICAL_FEATURES}")
print(f"Nombre de features numériques : {len(NUMERICAL_FEATURES)}")


# ============================================================
# 5. SÉPARATION TRAIN / TEST
# ============================================================

print("\n[3/6] Séparation entraînement / test...")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=TEST_SIZE,
    random_state=RANDOM_STATE,
    stratify=y
)

print(f"Flows d'entraînement : {len(X_train)}")
print(f"Flows de test : {len(X_test)}")

print("\nRépartition TRAIN :")
print(y_train.value_counts())

print("\nRépartition TEST :")
print(y_test.value_counts())


# ============================================================
# 6. CONSTRUCTION DU PRÉPROCESSEUR
# ============================================================

print("\n[4/6] Construction du préprocesseur...")

# Gestion des features numériques
numeric_pipeline = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="median")
        )
    ]
)

# Gestion des features catégorielles
categorical_pipeline = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="most_frequent")
        ),
        (
            "encoder",
            OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=False
            )
        )
    ]
)

# Combinaison des deux pipelines
preprocessor = ColumnTransformer(
    transformers=[
        (
            "numeric",
            numeric_pipeline,
            NUMERICAL_FEATURES
        ),
        (
            "categorical",
            categorical_pipeline,
            CATEGORICAL_FEATURES
        )
    ],
    remainder="drop",
    verbose_feature_names_out=False
)


# ============================================================
# 7. FIT ET TRANSFORMATION
# ============================================================

print("\n[5/6] Application du prétraitement...")

# IMPORTANT :
# fit_transform uniquement sur TRAIN
X_train_prepared = preprocessor.fit_transform(X_train)

# TEST : transformation uniquement
X_test_prepared = preprocessor.transform(X_test)

# Récupération des noms des features après encodage
feature_names = preprocessor.get_feature_names_out()

# Conversion en DataFrame
X_train_prepared = pd.DataFrame(
    X_train_prepared,
    columns=feature_names
)

X_test_prepared = pd.DataFrame(
    X_test_prepared,
    columns=feature_names
)

# Vérifier les valeurs finales
if np.isnan(X_train_prepared.to_numpy()).any():
    raise ValueError("Des NaN subsistent dans TRAIN.")

if np.isnan(X_test_prepared.to_numpy()).any():
    raise ValueError("Des NaN subsistent dans TEST.")

print(f"Nombre de features après encodage : {len(feature_names)}")


# ============================================================
# 8. SAUVEGARDE DES FICHIERS
# ============================================================

print("\n[6/6] Sauvegarde...")

# Sauvegarder les données brutes séparées
train_raw = X_train.copy()
train_raw["label"] = y_train

test_raw = X_test.copy()
test_raw["label"] = y_test

train_raw.to_csv(
    OUTPUT_DIR / "train_raw.csv",
    index=False
)

test_raw.to_csv(
    OUTPUT_DIR / "test_raw.csv",
    index=False
)

# Sauvegarder les données transformées
X_train_prepared.to_csv(
    OUTPUT_DIR / "X_train.csv",
    index=False
)

X_test_prepared.to_csv(
    OUTPUT_DIR / "X_test.csv",
    index=False
)

pd.DataFrame({"label": y_train}).to_csv(
    OUTPUT_DIR / "y_train.csv",
    index=False
)

pd.DataFrame({"label": y_test}).to_csv(
    OUTPUT_DIR / "y_test.csv",
    index=False
)

# Sauvegarder le préprocesseur
joblib.dump(
    preprocessor,
    OUTPUT_DIR / "preprocessor.joblib"
)

# Sauvegarder les noms des features transformées
with open(
    OUTPUT_DIR / "feature_names.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        list(feature_names),
        f,
        indent=4,
        ensure_ascii=False
    )

# Métadonnées
metadata = {
    "dataset": "dataset_v1.csv",
    "features_version": "FEATURES_V1",
    "original_features_count": len(FEATURES_V1),
    "transformed_features_count": len(feature_names),
    "categorical_features": CATEGORICAL_FEATURES,
    "numerical_features": NUMERICAL_FEATURES,
    "test_size": TEST_SIZE,
    "random_state": RANDOM_STATE,
    "train_samples": len(X_train),
    "test_samples": len(X_test),
    "train_distribution": {
        str(k): int(v)
        for k, v in y_train.value_counts().items()
    },
    "test_distribution": {
        str(k): int(v)
        for k, v in y_test.value_counts().items()
    },
    "sklearn_version": sklearn.__version__,
}

with open(
    OUTPUT_DIR / "split_metadata.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        metadata,
        f,
        indent=4,
        ensure_ascii=False
    )


# ============================================================
# 9. RÉSUMÉ FINAL
# ============================================================

print("\n==========================================")
print("       PRÉPARATION TERMINÉE")
print("==========================================")

print(f"\nDossier : {OUTPUT_DIR}")

print("\nFichiers générés :")
for file in sorted(OUTPUT_DIR.iterdir()):
    print(f" - {file.name}")

print("\nDimensions :")
print(f"X_train : {X_train_prepared.shape}")
print(f"X_test  : {X_test_prepared.shape}")

print("\nRépartition TRAIN :")
print(y_train.value_counts())

print("\nRépartition TEST :")
print(y_test.value_counts())

print("\nPréprocesseur sauvegardé avec succès.")
