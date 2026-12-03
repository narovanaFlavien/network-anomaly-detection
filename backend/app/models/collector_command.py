
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    JSON,
    Text,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class CollectorCommand(Base):
    __tablename__ = "collector_commands"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    collector_id: Mapped[int] = mapped_column(
        ForeignKey("collectors.id", ondelete="CASCADE"),
        nullable=False,
    )

    command: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    # Paramètres transmis au collector
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # PENDING, PROCESSING, COMPLETED ou FAILED
    status: Mapped[str] = mapped_column(
        String(30),
        default="PENDING",
        nullable=False,
    )

    # Résultat retourné par le collector
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    claimed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    executed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    collector = relationship("Collector", back_populates="commands")


# Index utile pour retrouver rapidement les commandes en attente
Index(
    "ix_collector_commands_collector_status",
    CollectorCommand.collector_id,
    CollectorCommand.status,
)
