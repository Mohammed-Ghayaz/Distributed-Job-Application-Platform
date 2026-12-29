from app.queue import rabbitmq
from unittest.mock import MagicMock, AsyncMock
import pytest
from uuid import uuid4

from app.queue.rabbitmq import publish_job

@pytest.mark.asyncio
async def test_publish_job_publishes_persistent_message():
    job_id = uuid4()
    client_id = uuid4()
    job_type = "notification-test"
    payload = {
        "message": "Hello Dispatcher"
    }

    mock_channel = MagicMock()
    mock_channel.is_closed = False
    mock_channel.default_exchange.publish = AsyncMock()

    rabbitmq.channel = mock_channel

    await publish_job(job_id, job_type, payload, client_id)

    mock_channel.default_exchange.publish.assert_awaited_once()

    published_message = (
        mock_channel.default_exchange.publish.call_args.args[0]
    )

    assert published_message.message_id == str(job_id)
    assert published_message.content_type == "application/json"


@pytest.mark.asyncio
async def test_publish_job_fails_when_channel_unavailable():
    rabbitmq.channel = None
    job_id = uuid4()
    client_id = uuid4()
    job_type = "notification-test"
    payload = {
        "message": "Hello Dispatcher"
    }

    with pytest.raises(RuntimeError, match="RabbitMQ channel is not available"):
        await publish_job(job_id, job_type, payload, client_id)