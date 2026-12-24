import aio_pika
from aio_pika.abc import AbstractRobustConnection

from app.core.config import settings

connection: AbstractRobustConnection | None = None


async def connect() -> AbstractRobustConnection:
    global connection

    connection = await aio_pika.connect_robust(
        settings.rabbitmq_url,
    )

    return connection


async def close() -> None:
    global connection

    if connection is not None:
        await connection.close()
        connection = None