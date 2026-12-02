
import json
from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================


PROJECT_DIR = Path(__file__).resolve().parents[1]
PATH_MAIN = PROJECT_DIR / 'datasets' / 'raw' / 'flows.csv'
PATH_NORMAL_EXTRA = PROJECT_DIR / 'datasets'/'raw'/'flows_normal_3_labeled.csv'


# Répertoire de sortie
OUTPUT_DIR = PROJECT_DIR / 'datasets' / 'processed'

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_CSV = OUTPUT_DIR / 'dataset_v1.csv'
OUTPUT_METADATA = OUTPUT_DIR / 'dataset_v1_metadata.json'

# Paramètres de sélection
N_SSH = 1500
N_PORT_SCAN = 1500

RANDOM_STATE = 42

# Par défaut, on conserve les flows même si des lignes
# identiques existent entre les deux fichiers NORMAL.
# Passer à True si l'on souhaite supprimer les doublons
# parfaitement identiques sur toutes les colonnes brutes.
DROP_EXACT_DUPLICATES = False


# ============================================================
# 2. DÉFINITION DES 46 FEATURES
# ============================================================

FEATURES_V1 = [
    # Protocole et destination
    "protocol",
    "ip_version",
    "dst_port",

    # Durée
    "bidirectional_duration_ms",
    "src2dst_duration_ms",
    "dst2src_duration_ms",

    # Nombre de paquets et octets
    "bidirectional_packets",
    "src2dst_packets",
    "dst2src_packets",
    "bidirectional_bytes",
    "src2dst_bytes",
    "dst2src_bytes",

    # Statistiques de taille des paquets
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

    # Inter-arrival time bidirectionnel
    "bidirectional_min_piat_ms",
    "bidirectional_mean_piat_ms",
    "bidirectional_stddev_piat_ms",
    "bidirectional_max_piat_ms",

    # Inter-arrival time source vers destination
    "src2dst_min_piat_ms",
    "src2dst_mean_piat_ms",
    "src2dst_stddev_piat_ms",
    "src2dst_max_piat_ms",

    # Inter-arrival time destination vers source
    "dst2src_min_piat_ms",
    "dst2src_mean_piat_ms",
    "dst2src_stddev_piat_ms",
    "dst2src_max_piat_ms",

    # Flags TCP : source vers destination
    "src2dst_syn_packets",
    "src2dst_ack_packets",
    "src2dst_rst_packets",
    "src2dst_fin_packets",
    "src2dst_psh_packets",

    # Flags TCP : destination vers source
    "dst2src_syn_packets",
    "dst2src_ack_packets",
    "dst2src_rst_packets",
    "dst2src_fin_packets",
    "dst2src_psh_packets",
]

EXPECTED_COLUMNS = FEATURES_V1 + ["label"]


# ============================================================
# 3. CHARGEMENT DES FICHIERS
# ============================================================

print("\n[1/7] Chargement des fichiers...")

if not PATH_MAIN.exists():
    raise FileNotFoundError(f"Fichier introuvable : {PATH_MAIN}")

if not PATH_NORMAL_EXTRA.exists():
    raise FileNotFoundError(
        f"Fichier introuvable : {PATH_NORMAL_EXTRA}"
    )

df_main = pd.read_csv(PATH_MAIN, low_memory=False)
df_normal_extra = pd.read_csv(
    PATH_NORMAL_EXTRA,
    low_memory=False
)

print(f"flows.csv : {len(df_main)} flows")
print(
    "flows_normal_3_labeled.csv : "
    f"{len(df_normal_extra)} flows"
)


# ============================================================
# 4. VÉRIFICATION DES COLONNES
# ============================================================

print("\n[2/7] Vérification des colonnes...")

required_columns = set(FEATURES_V1 + ["label"])

# application_name est nécessaire pour nettoyer les labels SSH
required_columns.add("application_name")

for filename, df in [
    ("flows.csv", df_main),
    ("flows_normal_3_labeled.csv", df_normal_extra),
]:
    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Colonnes manquantes dans {filename} : {sorted(missing)}"
        )

print("Les colonnes nécessaires sont présentes.")


# Normaliser les labels
df_main["label"] = (
    df_main["label"]
    .astype("string")
    .str.strip()
    .str.upper()
)

df_normal_extra["label"] = (
    df_normal_extra["label"]
    .astype("string")
    .str.strip()
    .str.upper()
)


# Vérifier le contenu du fichier NORMAL supplémentaire
extra_labels = set(
    df_normal_extra["label"].dropna().unique()
)

if not extra_labels.issubset({"NORMAL"}):
    raise ValueError(
        "Le fichier flows_normal_3_labeled.csv "
        f"contient des labels inattendus : {extra_labels}"
    )


# ============================================================
# 5. CONSTRUCTION DES TROIS CLASSES
# ============================================================

print("\n[3/7] Construction des classes...")


# ------------------------------------------------------------
# A. NORMAL
# ------------------------------------------------------------

normal_main = df_main[
    df_main["label"] == "NORMAL"
].copy()

normal_extra = df_normal_extra[
    df_normal_extra["label"] == "NORMAL"
].copy()

normal_flows = pd.concat(
    [normal_main, normal_extra],
    ignore_index=True
)

print(f"NORMAL provenant de flows.csv : {len(normal_main)}")
print(
    "NORMAL provenant du fichier supplémentaire : "
    f"{len(normal_extra)}"
)
print(f"Total NORMAL : {len(normal_flows)}")

# Optionnel : supprimer les lignes parfaitement identiques
if DROP_EXACT_DUPLICATES:
    before = len(normal_flows)

    normal_flows = normal_flows.drop_duplicates(
        keep="first"
    )

    print(
        f"Doublons exacts supprimés : "
        f"{before - len(normal_flows)}"
    )


# ------------------------------------------------------------
# B. SSH
# ------------------------------------------------------------

# On conserve uniquement les flows dont l'application
# détectée est réellement SSH.
ssh_flows = df_main[
    (df_main["label"] == "SSH_ATTACK") &
    (
        df_main["application_name"]
        .astype("string")
        .str.strip()
        .str.upper() == "SSH"
    )
].copy()

print(f"Flows SSH candidats : {len(ssh_flows)}")

if len(ssh_flows) < N_SSH:
    raise ValueError(
        f"Seulement {len(ssh_flows)} flows SSH disponibles. "
        f"Il en faut au moins {N_SSH}."
    )

# Sélection aléatoire de 1500 flows
ssh_flows = ssh_flows.sample(
    n=N_SSH,
    random_state=RANDOM_STATE
).copy()

# Remplacer SSH_ATTACK par SSH
ssh_flows["label"] = "SSH"

print(f"Flows SSH retenus : {len(ssh_flows)}")


# ------------------------------------------------------------
# C. PORT_SCAN
# ------------------------------------------------------------

port_scan_flows = df_main[
    df_main["label"] == "PORT_SCAN"
].copy()

print(f"Flows PORT_SCAN disponibles : {len(port_scan_flows)}")

if len(port_scan_flows) < N_PORT_SCAN:
    raise ValueError(
        f"Seulement {len(port_scan_flows)} flows PORT_SCAN "
        f"disponibles. Il en faut au moins {N_PORT_SCAN}."
    )

# Mélanger et sélectionner 1500 flows
port_scan_flows = port_scan_flows.sample(
    n=N_PORT_SCAN,
    random_state=RANDOM_STATE
).copy()

print(f"Flows PORT_SCAN retenus : {len(port_scan_flows)}")


# ============================================================
# 6. FUSION ET SÉLECTION DES FEATURES
# ============================================================

print("\n[4/7] Fusion des classes...")

dataset = pd.concat(
    [
        normal_flows,
        ssh_flows,
        port_scan_flows,
    ],
    ignore_index=True
)

# Mélanger l'ensemble du dataset
dataset = dataset.sample(
    frac=1,
    random_state=RANDOM_STATE
).reset_index(drop=True)

# Sélectionner uniquement les 46 features et le label
dataset = dataset[EXPECTED_COLUMNS].copy()

# Convertir les features en valeurs numériques (sauf: label et application_name).
# Les valeurs impossibles à convertir deviennent NaN.
for feature in FEATURES_V1:
    dataset[feature] = pd.to_numeric(
        dataset[feature],
        errors="coerce"
    )

print(f"Nombre total de flows : {len(dataset)}")
print(f"Nombre de colonnes : {len(dataset.columns)}")


# ============================================================
# 7. CONTRÔLES ET EXPORTATION
# ============================================================

print("\n[5/7] Vérification du dataset...")

# Vérifier les labels
expected_labels = {"NORMAL", "SSH", "PORT_SCAN"}

actual_labels = set(dataset["label"].dropna().unique())

if actual_labels != expected_labels:
    raise ValueError(
        f"Labels inattendus : {actual_labels}"
    )

# Vérifier les valeurs infinies
infinite_counts = {}

for feature in FEATURES_V1:
    infinite_counts[feature] = int(
        dataset[feature].isin([float("inf"), float("-inf")]).sum()
    )

total_infinite = sum(infinite_counts.values())

# Remplacer les valeurs infinies par NaN.
# L'imputation sera faite plus tard dans le pipeline ML.
dataset[FEATURES_V1] = dataset[FEATURES_V1].replace(
    [float("inf"), float("-inf")],
    float("nan")
)

# Résumé des valeurs manquantes
missing_counts = dataset[FEATURES_V1].isna().sum()

print("\nRépartition des classes :")
print(dataset["label"].value_counts())

print("\nValeurs manquantes par feature :")
print(missing_counts[missing_counts > 0])

print(f"\nNombre total de valeurs infinies détectées : {total_infinite}")

# Vérifier qu'aucune ligne n'est vide sur toutes les features
empty_feature_rows = dataset[FEATURES_V1].isna().all(axis=1).sum()

print(
    "Flows sans aucune feature exploitable : "
    f"{empty_feature_rows}"
)


# ============================================================
# 8. SAUVEGARDE
# ============================================================

print("\n[6/7] Sauvegarde du dataset...")

dataset.to_csv(
    OUTPUT_CSV,
    index=False,
    encoding="utf-8"
)

metadata = {
    "dataset_name": "dataset_v1",
    "features_version": "FEATURES_V1",
    "number_of_features": len(FEATURES_V1),
    "number_of_flows": len(dataset),
    "classes": {
        label: int(count)
        for label, count in dataset["label"].value_counts().items()
    },
    "source_files": [
        str(PATH_MAIN),
        str(PATH_NORMAL_EXTRA),
    ],
    "selection": {
        "normal": "All available NORMAL flows from both files",
        "ssh": f"Random sample of {N_SSH} flows with application_name=SSH",
        "port_scan": f"Random sample of {N_PORT_SCAN} flows",
        "random_state": RANDOM_STATE,
        "drop_exact_duplicates": DROP_EXACT_DUPLICATES,
    },
    "missing_values_per_feature": {
        feature: int(count)
        for feature, count in missing_counts.items()
    },
    "infinite_values_detected": total_infinite,
}

with open(OUTPUT_METADATA, "w", encoding="utf-8") as f:
    json.dump(metadata, f, indent=4, ensure_ascii=False)


# ============================================================
# 9. RÉSULTAT FINAL
# ============================================================

print("\n[7/7] Terminé !")

print("\n========================================")
print("         DATASET V1 GÉNÉRÉ")
print("========================================")

print(f"Fichier CSV : {OUTPUT_CSV}")
print(f"Métadonnées : {OUTPUT_METADATA}")

print(f"\nNombre de flows : {len(dataset)}")
print(f"Nombre de features : {len(FEATURES_V1)}")
print(f"Nombre de colonnes : {len(dataset.columns)}")

print("\nRépartition finale :")
print(dataset["label"].value_counts())

print("\nAperçu :")
print(dataset.head())

print("\nInformations du dataset :")
print(dataset.describe(include="all").T)
