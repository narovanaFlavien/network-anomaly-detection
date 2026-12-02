
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Boolean, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class MLModel(Base):
    __tablename__ = "ml_models"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)

    algorithm: Mapped[str] = mapped_column(
        String(50), default="EXTRA_TREES", nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), default="READY", nullable=False
    )

    artifact_path: Mapped[str] = mapped_column(Text, nullable=False)

    classes: Mapped[list] = mapped_column(JSON, nullable=False)
    feature_names: Mapped[list] = mapped_column(JSON, nullable=False)
    metrics: Mapped[dict | None] = mapped_column(JSON)

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    is_default: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    activated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    alerts = relationship("Alert", back_populates="model")
