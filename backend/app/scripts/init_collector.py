
import secrets
import socket

from app.db.session import SessionLocal
from app.models.collector import Collector


def initialize_collector():
    db = SessionLocal()

    try:
        # Vérifier si un collector existe déjà.
        existing_collector = db.query(Collector).first()

        if existing_collector:
            print("Un collector existe déjà.")
            print(f"ID       : {existing_collector.id}")
            print(f"Nom      : {existing_collector.name}")
            print(f"Statut   : {existing_collector.status}")
            print(
                "La clé existante ne sera pas affichée."
            )
            return

        # Générer une clé secrète.
        collector_key = secrets.token_urlsafe(48)

        collector = Collector(
            collector_key=collector_key,
            name="Collector principal",
            hostname=socket.gethostname(),
            status="STOPPED",
        )

        db.add(collector)
        db.commit()
        db.refresh(collector)

        print("\nCollector créé avec succès !")
        print(f"ID       : {collector.id}")
        print(f"Nom      : {collector.name}")
        print(f"Hostname : {collector.hostname}")
        print(f"Statut   : {collector.status}")

        print("\n===================================")
        print("CLÉ D'AUTHENTIFICATION DU COLLECTOR")
        print("===================================")
        print(collector_key)
        print("===================================")

        print(
            "\nConserve cette clé dans la configuration "
            "du collector. Ne la partage pas."
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    initialize_collector()
