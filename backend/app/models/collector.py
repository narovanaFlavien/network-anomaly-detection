
from datetime import datetime

from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Collector(Base):
    __tablename__ = "collectors"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    collector_key: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    hostname: Mapped[str | None] = mapped_column(String(150))
    status: Mapped[str] = mapped_column(
        String(30), default="STOPPED", nullable=False
    )
    current_interface: Mapped[str | None] = mapped_column(String(150))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )

    sessions = relationship(
        "CaptureSession",
        back_populates="collector",
        cascade="all, delete-orphan",
    )
    commands = relationship(
        "CollectorCommand",
        back_populates="collector",
        cascade="all, delete-orphan",
    )
