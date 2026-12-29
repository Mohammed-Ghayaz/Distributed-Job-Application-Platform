import json
from uuid import UUID

import aio_pika
from aio_pika import DeliveryMode, Message

from common.core.logging import get_logger

from app.core.config import settings


logger = get_logger("dispatcher", "queue.rabbitmq")

connection: aio_pika.abc.AbstractRobustConnection | None = None
channel: aio_pika.abc.AbstractChannel | None = None

JOBS_QUEUE_NAME = "jobs"


async def connect() -> None:
    global connection, channel

    connection = await aio_pika.connect_robust(
        settings.rabbitmq_url
    )

    channel = await connection.channel(
        publisher_confirms=True,
    )

    await channel.declare_queue(
        JOBS_QUEUE_NAME,
        durable=True,
    )

    logger.info("Connected to RabbitMQ")


async def close() -> None:
    global connection, channel

    if connection is not None and not connection.is_closed:
        await connection.close()

    connection = None
    channel = None

    logger.info("RabbitMQ connection closed")


async def publish_job(
    job_id: UUID,
    job_type: str,
    payload: dict,
    client_id: UUID,
) -> None:
    if channel is None or channel.is_closed:
        raise RuntimeError("RabbitMQ channel is not available")

    message_body = {
        "job_id": str(job_id),
        "job_type": job_type,
        "payload": payload,
        "client_id": str(client_id),
    }

    message = Message(
        body=json.dumps(message_body).encode(),
        delivery_mode=DeliveryMode.PERSISTENT,
        content_type="application/json",
        message_id=str(job_id),
    )

    await channel.default_exchange.publish(
        message,
        routing_key=JOBS_QUEUE_NAME,
    )

    logger.info(
        "Published job to RabbitMQ: %s",
        job_id,
    )