import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from common.core.logging import configure_logging, get_logger

from app.db.listener import listen_for_accepted_jobs
from app.db.session import engine
from app.queue.rabbitmq import connect, close


configure_logging()

logger = get_logger("dispatcher", "main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Dispatcher")

    # Verify PostgreSQL connectivity
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))

    logger.info("PostgreSQL connection successful")

    # Establish RabbitMQ connection
    await connect()

    logger.info("RabbitMQ connection successful")

    # Start PostgreSQL notification listener
    listener_task = asyncio.create_task(
        listen_for_accepted_jobs()
    )

    yield

    # Shutdown listener
    listener_task.cancel()

    try:
        await listener_task
    except asyncio.CancelledError:
        pass

    # Close connections
    await close()
    await engine.dispose()

    logger.info("Dispatcher shutdown complete")


app = FastAPI(
    title="Dispatcher",
    lifespan=lifespan,
)