
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


class Base(DeclarativeBase):
    """
    Classe de base de tous les modèles SQLAlchemy.
    """
    pass


engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)


