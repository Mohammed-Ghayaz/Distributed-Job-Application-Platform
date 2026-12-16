from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.schemas.job import JobSubmissionRequest, JobSubmissionResponse
from app.services.job_service import IdempotencyConflictError, submit_job


router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post(
    "",
    response_model=JobSubmissionResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_job(
    request: JobSubmissionRequest,
    db: AsyncSession = Depends(get_db_session),
) -> JobSubmissionResponse:
    try:
        return await submit_job(db, request)
    except IdempotencyConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Idempotency key was already used with a different job type or payload.",
        ) from exc
