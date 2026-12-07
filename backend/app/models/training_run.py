from datetime import datetime, timezone

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class TrainingRun(Base):
    __tablename__ = "training_runs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    capture_session_id: Mapped[int] = mapped_column(
        ForeignKey("capture_sessions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    # COLLECTING, READY, TRAINING, EVALUATING,
    # COMPLETED, REJECTED, FAILED
    status: Mapped[str] = mapped_column(
        String(30),
        default="COLLECTING",
        nullable=False,
    )

    total_flows: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    normal_flows: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    dataset_path: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    metrics: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    model_id: Mapped[int | None] = mapped_column(
        ForeignKey("ml_models.id", ondelete="SET NULL"),
        nullable=True,
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    capture_session = relationship(
        "CaptureSession",
        backref="training_run",
    )