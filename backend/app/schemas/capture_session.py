
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CaptureSessionCreate(BaseModel):
    collector_id: int = Field(gt=0)
    mode: str = Field(pattern="^(MONITORING|TRAINING)$")
    interface_name: str = Field(min_length=1, max_length=150)


class CaptureSessionUpdate(BaseModel):
    status: str | None = Field(default=None, max_length=30)
    flows_received: int | None = Field(default=None, ge=0)
    ended_at: datetime | None = None


class CaptureSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    collector_id: int
    mode: str
    interface_name: str
    status: str
    flows_received: int
    started_at: datetime
    ended_at: datetime | None
