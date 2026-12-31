from app.queue.rabbitmq import publish_job
import psycopg
from uuid import UUID
import asyncio

from common.core.logging import get_logger

from app.core.config import settings
from app.services.job_service import get_job_by_id, mark_job_queued

logger = get_logger("dispatcher", "db.listener")


async def listen_for_accepted_jobs() -> None:
    database_url = (
        settings.database_url
        .render_as_string(hide_password=False)
        .replace(
            "postgresql+psycopg://",
            "postgresql://",
            1,
        )
    )

    try:
        async with await psycopg.AsyncConnection.connect(
            database_url,
            autocommit=True,
        ) as conn:
            await conn.execute("LISTEN job_accepted")

            logger.info("Listening for accepted jobs")

            async for notification in conn.notifies():
                try:
                    job_id = UUID(notification.payload)

                except ValueError:
                    logger.error("Invalid Job ID received in notification %s", notification.payload)
                    continue

                try:
                    logger.info("Received Job ID for notification %s", job_id)
                
                    job = await get_job_by_id(job_id)

                    if job is None:
                        continue

                    if job.status != "ACCEPTED":
                        logger.error("Job %s has an unexpected status: %s", job_id, job.status)
                        continue

                    await publish_job(job.id, job.job_type, job.payload, job.client_id)

                    logger.info(
                        "Job published to RabbitMQ: %s",
                        job.id,
                    )

                    transitioned = await mark_job_queued(job.id)

                    if transitioned:
                        logger.info(
                            "Job status updated to QUEUED: %s",
                            job.id,
                        )
                    else:
                        logger.warning(
                            "Job %s was not transitioned to QUEUED",
                            job.id,
                        )

                except Exception:
                    logger.exception(
                        "Failed to process accepted job: %s",
                        job_id,
                    )

    except Exception:
        logger.exception(
            "PostgreSQL notification listener failed"
        )
        raise


async def run_listener() -> None:
    while True:
        try:
            await listen_for_accepted_jobs()

        except asyncio.CancelledError:
            raise

        except Exception:
            logger.warning(
                "Listener disconnected. Retrying in 5 seconds..."
            )

        await asyncio.sleep(5)