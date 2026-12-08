
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CollectorBase(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    hostname: str | None = Field(default=None, max_length=150)


class CollectorCreate(CollectorBase):
    collector_key: str = Field(min_length=1, max_length=100)


class CollectorUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    hostname: str | None = Field(default=None, max_length=150)
    status: str | None = Field(default=None, max_length=30)
    current_interface: str | None = Field(default=None, max_length=150)


class CollectorHeartbeat(BaseModel):
    status: str = Field(max_length=30)
    current_interface: str | None = Field(
        default=None,
        max_length=150
    )


class CollectorResponse(CollectorBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    collector_key: str
    status: str
    current_interface: str | None
    last_seen_at: datetime | None
    created_at: datetime

class CollectorPublicResponse(CollectorBase):
    """Informations du collector accessibles au frontend."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    current_interface: str | None
    last_seen_at: datetime | None
    created_at: datetime
