
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


CommandType = Literal[
    "START_MONITORING",
    "STOP_MONITORING",
    "START_TRAINING",
    "STOP_TRAINING",
    "GET_STATUS",
]

CommandStatus = Literal[
    "PENDING",
    "PROCESSING",
    "COMPLETED",
    "FAILED",
]


class CollectorCommandCreate(BaseModel):
    command: CommandType
    payload: dict | None = None

    model_config = ConfigDict(extra="forbid")


class CollectorCommandResult(BaseModel):
    status: Literal["COMPLETED", "FAILED"]
    result: dict | None = None
    error_message: str | None = None

    model_config = ConfigDict(extra="forbid")


class CollectorCommandResponse(BaseModel):
    id: int
    collector_id: int
    command: CommandType
    payload: dict | None
    status: CommandStatus
    result: dict | None
    error_message: str | None
    created_at: datetime
    claimed_at: datetime | None
    executed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
