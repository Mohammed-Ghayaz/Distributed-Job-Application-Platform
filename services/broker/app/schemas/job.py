from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    ACCEPTED = "ACCEPTED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class JobSubmissionRequest(BaseModel):
    client_id: UUID
    job_type: str = Field(min_length=1, max_length=100)
    payload: dict[str, Any]
    idempotency_key: str = Field(min_length=1, max_length=255)


class JobSubmissionResponse(BaseModel):
    job_id: UUID
    status: JobStatus
    created_at: datetime
