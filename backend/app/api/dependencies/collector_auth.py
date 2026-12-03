
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.collector_repository import CollectorRepository


def get_authenticated_collector(
    collector_key: str | None = Header(
        default=None,
        # ...,
        alias="X-Collector-Key",
        description="Clé secrète du collector",
    ),
    db: Session = Depends(get_db),
):
    """
    Authentifie un collector à partir de sa clé secrète.
    Retourne l'objet Collector si la clé est valide.
    """
    if not collector_key:
        raise HTTPException(
        status_code=401,
        detail="Clé d'authentification manquante.",
    )

    repository = CollectorRepository(db)

    collector = repository.get_by_key(collector_key)

    if collector is None:
        raise HTTPException(
            status_code=401,
            detail="Clé d'authentification du collector invalide.",
        )

    return collector
