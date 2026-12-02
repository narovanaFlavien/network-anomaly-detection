
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    DateTime,
    Integer,
    Float,
    ForeignKey,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    session_id: Mapped[int | None] = mapped_column(
        ForeignKey("capture_sessions.id", ondelete="SET NULL")
    )

    model_id: Mapped[int | None] = mapped_column(
        ForeignKey("ml_models.id", ondelete="SET NULL")
    )

    src_ip: Mapped[str | None] = mapped_column(String(45))
    dst_ip: Mapped[str | None] = mapped_column(String(45))

    src_port: Mapped[int | None] = mapped_column(Integer)
    dst_port: Mapped[int | None] = mapped_column(Integer)

    protocol: Mapped[str | None] = mapped_column(String(20))

    predicted_class: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    confidence: Mapped[float | None] = mapped_column(Float)

    severity: Mapped[str] = mapped_column(
        String(20), default="MEDIUM", nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), default="NEW", nullable=False
    )

    message: Mapped[str | None] = mapped_column(Text)

    flow_summary: Mapped[dict | None] = mapped_column(JSON)

    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    model = relationship("MLModel", back_populates="alerts")
