
# ============================================================
# TRAIN.PY
# Phase 3 - Entraînement Extra Trees Classifier
# ============================================================

import json
import time
from pathlib import Path
import shutil

import joblib
import numpy as np
import pandas as pd
import sklearn

from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


# ============================================================
# 1. CONFIGURATION
# ============================================================


PROJECT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_DIR / 'datasets' / 'processed' / 'splits'

# Modèle et résultats
OUTPUT_DIR = PROJECT_DIR / 'artifacts' / 'extra_trees_v1'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Classes du modèle
CLASS_NAMES = [
    'NORMAL',
    'SSH',
    'PORT_SCAN'
]

RANDOM_STATE = 42

# Hyperparamètres du modèle
MODEL_PARAMS = {
    'n_estimators': 300,
    'criterion': 'gini',
    'max_depth': None,
    'min_samples_split': 2,
    'min_samples_leaf': 1,
    'max_features': 'sqrt',
    'class_weight': 'balanced',
    'random_state': RANDOM_STATE,
    'n_jobs': -1,
}


# ============================================================
# 2. CHARGEMENT DES DONNÉES
# ============================================================

print("\n[1/6] Chargement des données...")

def load_csv(filename):
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}"
        )

    return pd.read_csv(path)


X_train = load_csv('X_train.csv')
X_test = load_csv('X_test.csv')

y_train = load_csv('y_train.csv')['label']
y_test = load_csv('y_test.csv')['label']

# Réinitialiser les index pour éviter les décalages
X_train = X_train.reset_index(drop=True)
X_test = X_test.reset_index(drop=True)

y_train = y_train.reset_index(drop=True)
y_test = y_test.reset_index(drop=True)

print(f"X_train : {X_train.shape}")
print(f"X_test  : {X_test.shape}")

print("\nRépartition TRAIN :")
print(y_train.value_counts())

print("\nRépartition TEST :")
print(y_test.value_counts())


# ============================================================
# 3. VALIDATION DES DONNÉES
# ============================================================

print("\n[2/6] Validation des données...")

if len(X_train) != len(y_train):
    raise ValueError(
        "Le nombre de lignes de X_train et y_train diffère."
    )

if len(X_test) != len(y_test):
    raise ValueError(
        "Le nombre de lignes de X_test et y_test diffère."
    )

if list(X_train.columns) != list(X_test.columns):
    raise ValueError(
        "Les colonnes de X_train et X_test ne correspondent pas."
    )

if X_train.isna().any().any() or X_test.isna().any().any():
    raise ValueError(
        "Des valeurs manquantes subsistent dans les données."
    )

if not np.isfinite(X_train.to_numpy(dtype=float)).all():
    raise ValueError("Valeurs infinies ou non finies dans X_train.")

if not np.isfinite(X_test.to_numpy(dtype=float)).all():
    raise ValueError("Valeurs infinies ou non finies dans X_test.")

if set(y_train.unique()) != set(CLASS_NAMES):
    raise ValueError(
        f"Classes TRAIN incorrectes : {set(y_train.unique())}"
    )

if set(y_test.unique()) != set(CLASS_NAMES):
    raise ValueError(
        f"Classes TEST incorrectes : {set(y_test.unique())}"
    )

print("Validation réussie.")


# ============================================================
# 4. CONSTRUCTION ET ENTRAÎNEMENT DU MODÈLE
# ============================================================

print("\n[3/6] Construction du modèle Extra Trees...")

model = ExtraTreesClassifier(**MODEL_PARAMS)

print("\nParamètres :")
for name, value in MODEL_PARAMS.items():
    print(f"  {name}: {value}")


print("\nDébut de l'entraînement...")

start_time = time.time()

model.fit(X_train, y_train)

training_time = time.time() - start_time

print(f"\nEntraînement terminé en {training_time:.2f} secondes.")


# ============================================================
# 5. PRÉDICTIONS ET ÉVALUATION
# ============================================================

print("\n[4/6] Évaluation du modèle...")

y_pred = model.predict(X_test)

# Probabilités prédites
y_proba = model.predict_proba(X_test)

# Métriques globales
accuracy = accuracy_score(y_test, y_pred)

macro_precision = precision_score(
    y_test,
    y_pred,
    average='macro',
    zero_division=0
)

macro_recall = recall_score(
    y_test,
    y_pred,
    average='macro',
    zero_division=0
)

macro_f1 = f1_score(
    y_test,
    y_pred,
    average='macro',
    zero_division=0
)

weighted_f1 = f1_score(
    y_test,
    y_pred,
    average='weighted',
    zero_division=0
)

# Rapport détaillé
report = classification_report(
    y_test,
    y_pred,
    labels=CLASS_NAMES,
    output_dict=True,
    zero_division=0
)

report_text = classification_report(
    y_test,
    y_pred,
    labels=CLASS_NAMES,
    zero_division=0
)

# Matrice de confusion
cm = confusion_matrix(
    y_test,
    y_pred,
    labels=CLASS_NAMES
)

print("\n========================================")
print("          RÉSULTATS DU MODÈLE")
print("========================================")

print(f"\nAccuracy       : {accuracy:.4f}")
print(f"Macro Precision: {macro_precision:.4f}")
print(f"Macro Recall   : {macro_recall:.4f}")
print(f"Macro F1-score : {macro_f1:.4f}")
print(f"Weighted F1    : {weighted_f1:.4f}")

print("\nRapport de classification :")
print(report_text)

print("\nMatrice de confusion :")
print(
    pd.DataFrame(
        cm,
        index=CLASS_NAMES,
        columns=CLASS_NAMES
    )
)


# ============================================================
# 6. IMPORTANCE DES FEATURES
# ============================================================

print("\n[5/6] Calcul de l'importance des features...")

feature_importance = pd.DataFrame({
    'feature': X_train.columns,
    'importance': model.feature_importances_
})

feature_importance = feature_importance.sort_values(
    by='importance',
    ascending=False
).reset_index(drop=True)

print("\nTop 20 des features les plus importantes :")
print(feature_importance.head(20).to_string(index=False))


# ============================================================
# 7. SAUVEGARDE DES ARTEFACTS
# ============================================================

print("\n[6/6] Sauvegarde des artefacts...")

# Sauvegarder le modèle
joblib.dump(
    model,
    OUTPUT_DIR / 'model.joblib'
)

shutil.copy2(
    DATA_DIR / 'preprocessor.joblib',
    OUTPUT_DIR / 'preprocessor.joblib'
)

shutil.copy2(
    DATA_DIR / 'feature_names.json',
    OUTPUT_DIR / 'feature_names.json'
)

# Sauvegarder les métriques
metrics = {
    'model_name': 'ExtraTreesClassifier',
    'classes': CLASS_NAMES,
    'accuracy': float(accuracy),
    'macro_precision': float(macro_precision),
    'macro_recall': float(macro_recall),
    'macro_f1': float(macro_f1),
    'weighted_f1': float(weighted_f1),
    'training_time_seconds': float(training_time),
    'classification_report': report,
    'confusion_matrix': cm.tolist(),
    'random_state': RANDOM_STATE,
    'model_parameters': MODEL_PARAMS,
    'sklearn_version': sklearn.__version__,
    'training_samples': len(X_train),
    'test_samples': len(X_test),
    'transformed_features': list(X_train.columns),
}

with open(
    OUTPUT_DIR / 'metrics.json',
    'w',
    encoding='utf-8'
) as f:
    json.dump(
        metrics,
        f,
        indent=4,
        ensure_ascii=False
    )

# Sauvegarder la matrice de confusion
cm_df = pd.DataFrame(
    cm,
    index=CLASS_NAMES,
    columns=CLASS_NAMES
)

cm_df.to_csv(
    OUTPUT_DIR / 'confusion_matrix.csv',
    index=True
)

# Sauvegarder les importances
feature_importance.to_csv(
    OUTPUT_DIR / 'feature_importance.csv',
    index=False
)

# Sauvegarder les prédictions et probabilités
predictions = pd.DataFrame({
    'y_true': y_test,
    'y_pred': y_pred,
    'prob_NORMAL': y_proba[:, list(model.classes_).index('NORMAL')],
    'prob_SSH': y_proba[:, list(model.classes_).index('SSH')],
    'prob_PORT_SCAN': y_proba[:, list(model.classes_).index('PORT_SCAN')],
})

predictions.to_csv(
    OUTPUT_DIR / 'test_predictions.csv',
    index=False
)


# ============================================================
# 8. RÉSUMÉ FINAL
# ============================================================

print("\n========================================")
print("       ENTRAÎNEMENT TERMINÉ")
print("========================================")

print(f"\nDossier : {OUTPUT_DIR}")

print("\nArtefacts générés :")

for file in sorted(OUTPUT_DIR.iterdir()):
    print(f" - {file.name}")

print("\nMétriques principales :")
print(f"Accuracy  : {accuracy:.4f}")
print(f"Macro F1  : {macro_f1:.4f}")
print(f"Macro Recall : {macro_recall:.4f}")

print("\nLe modèle Extra Trees est prêt.")
