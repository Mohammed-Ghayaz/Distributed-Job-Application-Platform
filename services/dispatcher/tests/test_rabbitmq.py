from app.queue import rabbitmq
from unittest.mock import MagicMock, AsyncMock, patch
import pytest
from uuid import uuid4

from app.queue.rabbitmq import publish_job
from app.core.config import settings
from app.queue.rabbitmq import connect, close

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



@pytest.mark.asyncio
async def test_connect_establishes_connection_and_declares_durable_queue():
    mock_connection = MagicMock()
    mock_connection.channel = AsyncMock()

    mock_channel = MagicMock()
    mock_channel.declare_queue = AsyncMock()

    mock_connection.channel.return_value = mock_channel

    with (
        patch(
            "app.queue.rabbitmq.aio_pika.connect_robust",
            new_callable=AsyncMock,
        ) as mock_connect_robust,
        patch(
            "app.queue.rabbitmq.connection",
            None,
        ),
        patch(
            "app.queue.rabbitmq.channel",
            None,
        ),
    ):
        mock_connect_robust.return_value = mock_connection

        await connect()

        mock_connect_robust.assert_awaited_once_with(
            settings.rabbitmq_url
        )

        mock_connection.channel.assert_awaited_once_with(
            publisher_confirms=True
        )

        mock_channel.declare_queue.assert_awaited_once_with(
            "jobs",
            durable=True,
        )



@pytest.mark.asyncio
async def test_close_closes_open_connection_and_resets_globals():
    mock_connection = MagicMock()
    mock_connection.is_closed = False
    mock_connection.close = AsyncMock()

    mock_channel = MagicMock()

    with (
        patch(
            "app.queue.rabbitmq.connection",
            mock_connection,
        ),
        patch(
            "app.queue.rabbitmq.channel",
            mock_channel,
        ),
    ):
        await close()

        mock_connection.close.assert_awaited_once()

        assert rabbitmq.connection is None
        assert rabbitmq.channel is None



@pytest.mark.asyncio
async def test_close_skips_already_closed_connection():
    mock_connection = MagicMock()
    mock_connection.is_closed = True
    mock_connection.close = AsyncMock()

    mock_channel = MagicMock()

    with (
        patch(
            "app.queue.rabbitmq.connection",
            mock_connection,
        ),
        patch(
            "app.queue.rabbitmq.channel",
            mock_channel,
        ),
    ):
        await close()

        mock_connection.close.assert_not_awaited()

        assert rabbitmq.connection is None
        assert rabbitmq.channel is None



@pytest.mark.asyncio
async def test_close_handles_missing_connection():
    mock_channel = MagicMock()

    with (
        patch(
            "app.queue.rabbitmq.connection",
            None,
        ),
        patch(
            "app.queue.rabbitmq.channel",
            mock_channel,
        ),
    ):
        await close()

        assert rabbitmq.connection is None
        assert rabbitmq.channel is None



@pytest.mark.asyncio
async def test_connect_raises_when_rabbitmq_is_unavailable():
    with (
        patch(
            "app.queue.rabbitmq.aio_pika.connect_robust",
            new_callable=AsyncMock,
        ) as mock_connect_robust,
        patch(
            "app.queue.rabbitmq.connection",
            None,
        ),
        patch(
            "app.queue.rabbitmq.channel",
            None,
        ),
    ):
        mock_connect_robust.side_effect = RuntimeError(
            "RabbitMQ unavailable"
        )

        with pytest.raises(
            RuntimeError,
            match="RabbitMQ unavailable",
        ):
            await connect()

