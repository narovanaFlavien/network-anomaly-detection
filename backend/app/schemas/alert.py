
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AlertBase(BaseModel):
    predicted_class: str = Field(min_length=1, max_length=50)
    confidence: float | None = Field(default=None, ge=0, le=1)
    severity: str = Field(default="MEDIUM", max_length=20)
    message: str | None = None


class AlertCreate(AlertBase):
    session_id: int | None = None
    model_id: int | None = None

    src_ip: str | None = Field(default=None, max_length=45)
    dst_ip: str | None = Field(default=None, max_length=45)

    src_port: int | None = Field(default=None, ge=0, le=65535)
    dst_port: int | None = Field(default=None, ge=0, le=65535)

    protocol: str | None = Field(default=None, max_length=20)

    flow_summary: dict | None = None


class AlertUpdate(BaseModel):
    status: str | None = Field(default=None, max_length=30)
    severity: str | None = Field(default=None, max_length=20)
    message: str | None = None


class AlertResponse(AlertBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int | None
    model_id: int | None

    src_ip: str | None
    dst_ip: str | None

    src_port: int | None
    dst_port: int | None

    protocol: str | None

    status: str
    flow_summary: dict | None

    detected_at: datetime
