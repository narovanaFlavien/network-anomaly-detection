
import secrets
import socket

from datetime import datetime, timezone

from sqlalchemy import select

from app.db.session import SessionLocal

from app.models.collector import Collector
from app.models.ml_model import MLModel

from app.ml.model_loader import load_extra_trees_model


DEFAULT_MODEL_NAME = "Extra Trees - Modèle par défaut"
DEFAULT_MODEL_VERSION = "1.0.0"

DEFAULT_ARTIFACT_PATH = (
    "app/ml/artifacts/extra_trees_v1"
)


def initialize_collector(db):
    """
    Crée le collector principal s'il n'existe pas.
    """

    collector = db.scalar(
        select(Collector)
        .order_by(Collector.id)
        .limit(1)
    )

    if collector is not None:
        print("\nUn collector existe déjà.")
        print(f"ID       : {collector.id}")
        print(f"Nom      : {collector.name}")
        print(f"Statut   : {collector.status}")

        return collector, None

    # Générer une clé secrète
    collector_key = secrets.token_urlsafe(48)

    collector = Collector(
        collector_key=collector_key,
        name="Collector principal",
        hostname=socket.gethostname(),
        status="STOPPED",
    )

    db.add(collector)
    db.flush()

    print("\nCollector principal créé.")
    print(f"ID       : {collector.id}")
    print(f"Nom      : {collector.name}")
    print(f"Hostname : {collector.hostname}")
    print(f"Statut   : {collector.status}")

    return collector, collector_key


def initialize_default_model(db):
    """
    Enregistre le modèle Extra Trees par défaut
    dans la table ml_models.
    """

    # Charger et vérifier les artefacts
    bundle = load_extra_trees_model()

    # Vérifier si un modèle par défaut existe déjà
    default_model = db.scalar(
        select(MLModel)
        .where(MLModel.is_default.is_(True))
        .order_by(MLModel.id)
        .limit(1)
    )

    # Vérifier si un modèle est déjà actif
    active_model = db.scalar(
        select(MLModel)
        .where(MLModel.is_active.is_(True))
        .order_by(MLModel.id)
        .limit(1)
    )

    now = datetime.now(timezone.utc)

    if default_model is None:

        # Le modèle par défaut devient actif uniquement
        # si aucun autre modèle n'est déjà actif.
        should_activate = active_model is None

        default_model = MLModel(
            name=DEFAULT_MODEL_NAME,
            version=DEFAULT_MODEL_VERSION,
            algorithm="EXTRA_TREES",
            status="READY",

            artifact_path=DEFAULT_ARTIFACT_PATH,

            classes=bundle.classes,
            feature_names=bundle.raw_feature_names,
            metrics=bundle.metrics,

            is_default=True,
            is_active=should_activate,

            activated_at=now if should_activate else None,
        )

        db.add(default_model)
        db.flush()

        print("\nModèle Extra Trees par défaut créé.")

    else:

        # Actualiser les métadonnées du modèle existant
        default_model.name = DEFAULT_MODEL_NAME
        default_model.version = DEFAULT_MODEL_VERSION
        default_model.algorithm = "EXTRA_TREES"
        default_model.status = "READY"

        default_model.artifact_path = DEFAULT_ARTIFACT_PATH

        default_model.classes = bundle.classes
        default_model.feature_names = bundle.raw_feature_names
        default_model.metrics = bundle.metrics

        # Ne pas désactiver un autre modèle actif.
        if not default_model.is_active and active_model is None:
            default_model.is_active = True
            default_model.activated_at = now

        print("\nLe modèle Extra Trees par défaut existe déjà.")
        print("Ses métadonnées ont été actualisées.")

    print(f"ID       : {default_model.id}")
    print(f"Nom      : {default_model.name}")
    print(f"Version  : {default_model.version}")
    print(f"Algorithme : {default_model.algorithm}")
    print(f"Statut   : {default_model.status}")
    print(f"Actif    : {default_model.is_active}")
    print(f"Défaut   : {default_model.is_default}")

    return default_model


def initialize():
    db = SessionLocal()
    collector_key = None

    try:
        print("======================================")
        print(" INITIALISATION DU SYSTEME")
        print("======================================")

        # 1. Initialiser le collector
        collector, collector_key = initialize_collector(db)

        # 2. Initialiser le modèle par défaut
        default_model = initialize_default_model(db)

        # 3. Enregistrer toutes les modifications
        db.commit()

        db.refresh(collector)
        db.refresh(default_model)

        print("\n======================================")
        print(" INITIALISATION TERMINEE")
        print("======================================")

        print(f"Collector ID : {collector.id}")
        print(f"ML Model ID  : {default_model.id}")

        if collector_key is not None:
            print("\n======================================")
            print("CLE D'AUTHENTIFICATION DU COLLECTOR")
            print("======================================")
            print(collector_key)
            print("======================================")

            print(
                "\nConserve cette clé dans la configuration "
                "du collector. Ne la partage pas."
            )

        else:
            print(
                "\nLa clé existante du collector "
                "n'a pas été affichée."
            )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    initialize()
