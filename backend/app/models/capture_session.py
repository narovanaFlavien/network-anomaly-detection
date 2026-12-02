
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class CaptureSession(Base):
    __tablename__ = "capture_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    collector_id: Mapped[int] = mapped_column(
        ForeignKey("collectors.id", ondelete="CASCADE"),
        nullable=False,
    )

    mode: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # MONITORING ou TRAINING

    interface_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), default="RUNNING", nullable=False
    )

    flows_received: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )

    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    collector = relationship(
        "Collector",
        back_populates="sessions",
    )
