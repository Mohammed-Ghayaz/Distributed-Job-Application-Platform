from uuid import UUID

from sqlalchemy import select, update

from common.core.logging import get_logger
from common.models.job import Job
from common.models.enums import JobStatus

from app.db.session import AsyncSessionLocal


logger = get_logger("dispatcher", "services.job_service")


async def get_job_by_id(job_id: UUID) -> Job | None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Job).where(Job.id == job_id)
        )

        job = result.scalar_one_or_none()

        if job is None:
            logger.warning("Job not found: %s", job_id)

        return job

async def mark_job_queued(job_id: UUID) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            update(Job)
            .where(
                Job.id == job_id,
                Job.status == JobStatus.ACCEPTED,
            )
            .values(status=JobStatus.QUEUED)
        )

        await session.commit()

        return result.rowcount == 1