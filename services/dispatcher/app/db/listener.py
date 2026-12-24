import psycopg

from common.core.logging import get_logger

from app.core.config import settings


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
                logger.info(
                    "Received job notification: %s",
                    notification.payload,
                )

    except Exception:
        logger.exception(
            "PostgreSQL notification listener failed"
        )
        raise