from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, status

from app.schemas.job import JobSubmissionRequest, JobSubmissionResponse, JobStatus

app = FastAPI(
    title="Distributed Job Processing Platform - Broker",
    version="0.1.0",
)

@app.post(
    "/jobs",
    response_model=JobSubmissionResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def submit_job(request: JobSubmissionRequest):
    return JobSubmissionResponse(
        job_id=uuid4(),
        status=JobStatus.ACCEPTED,
        created_at=datetime.now(timezone.utc),
    )


@app.get("/health")
async def health_check():
    return {"status": "healthy"}