from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.schemas.job import JobSubmissionRequest, JobSubmissionResponse, JobStatus


class IdempotencyConflictError(Exception):
    """Raised when an idempotency key is reused for a different job request."""


async def _find_existing_job(
    db: AsyncSession,
    request: JobSubmissionRequest,
) -> Job | None:
    result = await db.execute(
        select(Job).where(
            Job.client_id == request.client_id,
            Job.idempotency_key == request.idempotency_key,
        )
    )
    return result.scalar_one_or_none()


def _response_for(job: Job) -> JobSubmissionResponse:
    return JobSubmissionResponse(
        job_id=job.id,
        status=JobStatus(job.status),
        created_at=job.created_at,
    )


def _validate_idempotent_replay(
    existing: Job,
    request: JobSubmissionRequest,
) -> JobSubmissionResponse:
    if existing.job_type != request.job_type or existing.payload != request.payload:
        raise IdempotencyConflictError
    return _response_for(existing)


async def submit_job(
    db: AsyncSession,
    request: JobSubmissionRequest,
) -> JobSubmissionResponse:
    existing = await _find_existing_job(db, request)
    if existing is not None:
        return _validate_idempotent_replay(existing, request)

    job = Job(
        client_id=request.client_id,
        job_type=request.job_type,
        payload=request.payload,
        idempotency_key=request.idempotency_key,
        status=JobStatus.ACCEPTED.value,
    )
    db.add(job)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        existing = await _find_existing_job(db, request)
        if existing is None:
            raise
        return _validate_idempotent_replay(existing, request)

    return _response_for(job)
