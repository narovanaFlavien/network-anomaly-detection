from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


TrainingStatus = Literal[
    "COLLECTING",
    "READY",
    "TRAINING",
    "EVALUATING",
    "COMPLETED",
    "REJECTED",
    "FAILED",
]


class TrainingRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    capture_session_id: int
    status: TrainingStatus

    total_flows: int
    normal_flows: int

    dataset_path: str | None
    metrics: dict | None
    model_id: int | None

    started_at: datetime
    completed_at: datetime | None
    error_message: str | None