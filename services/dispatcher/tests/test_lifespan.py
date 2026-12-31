import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.main import lifespan

@pytest.mark.asyncio
async def test_lifespan_shuts_down_cleanly():
    app = MagicMock()

    listener_started = asyncio.Event()
    listener_cancelled = asyncio.Event()

    mock_conn = MagicMock()
    mock_conn.execute = AsyncMock()

    mock_engine_connect = MagicMock()
    mock_engine_connect.return_value.__aenter__.return_value = mock_conn

    async def fake_listener():
        listener_started.set()

        try:
            await asyncio.Event().wait()

        except asyncio.CancelledError:
            listener_cancelled.set()
            raise

    mock_run_listener = AsyncMock(side_effect=fake_listener)

    with (
        patch(
            "sqlalchemy.ext.asyncio.AsyncEngine.connect",
            mock_engine_connect,
        ),
        patch(
            "app.main.connect",
            new_callable=AsyncMock,
        ) as mock_rabbit_connect,
        patch(
            "app.main.run_listener",
            mock_run_listener,
        ),
        patch(
            "app.main.close",
            new_callable=AsyncMock,
        ) as mock_rabbit_close,
        patch(
            "sqlalchemy.ext.asyncio.AsyncEngine.dispose",
            new_callable=AsyncMock,
        ) as mock_engine_dispose,
    ):
        async with lifespan(app):
            await listener_started.wait()

    mock_conn.execute.assert_awaited_once()
    mock_rabbit_connect.assert_awaited_once()
    mock_run_listener.assert_awaited_once()

    assert listener_cancelled.is_set()

    mock_rabbit_close.assert_awaited_once()
    mock_engine_dispose.assert_awaited_once()



@pytest.mark.asyncio
async def test_lifespan_fails_when_postgres_is_unavailable():
    app = MagicMock()

    mock_engine_connect = MagicMock()
    mock_engine_connect.return_value.__aenter__.side_effect = RuntimeError(
        "PostgreSQL unavailable"
    )

    with (
        patch(
            "sqlalchemy.ext.asyncio.AsyncEngine.connect",
            mock_engine_connect,
        ),
        patch(
            "app.main.connect",
            new_callable=AsyncMock,
        ) as mock_rabbit_connect,
        patch(
            "app.main.run_listener",
            new_callable=AsyncMock,
        ) as mock_run_listener,
        patch(
            "app.main.close",
            new_callable=AsyncMock,
        ) as mock_rabbit_close,
        patch(
            "sqlalchemy.ext.asyncio.AsyncEngine.dispose",
            new_callable=AsyncMock,
        ) as mock_engine_dispose,
    ):
        with pytest.raises(RuntimeError, match="PostgreSQL unavailable"):
            async with lifespan(app):
                pass

    mock_rabbit_connect.assert_not_awaited()
    mock_run_listener.assert_not_awaited()
    mock_rabbit_close.assert_not_awaited()
    mock_engine_dispose.assert_not_awaited()



@pytest.mark.asyncio
async def test_lifespan_fails_when_rabbitmq_is_unavailable():
    app = MagicMock()

    mock_conn = MagicMock()
    mock_conn.execute = AsyncMock()

    mock_engine_connect = MagicMock()
    mock_engine_connect.return_value.__aenter__.return_value = mock_conn

    with (
        patch(
            "sqlalchemy.ext.asyncio.AsyncEngine.connect",
            mock_engine_connect,
        ),
        patch(
            "app.main.connect",
            new_callable=AsyncMock,
        ) as mock_rabbit_connect,
        patch(
            "app.main.run_listener",
            new_callable=AsyncMock,
        ) as mock_run_listener,
        patch(
            "app.main.close",
            new_callable=AsyncMock,
        ) as mock_rabbit_close,
        patch(
            "sqlalchemy.ext.asyncio.AsyncEngine.dispose",
            new_callable=AsyncMock,
        ) as mock_engine_dispose,
    ):
        mock_rabbit_connect.side_effect = RuntimeError(
            "RabbitMQ unavailable"
        )

        with pytest.raises(RuntimeError, match="RabbitMQ unavailable"):
            async with lifespan(app):
                pass

    mock_conn.execute.assert_awaited_once()
    mock_rabbit_connect.assert_awaited_once()
    mock_run_listener.assert_not_awaited()
    mock_rabbit_close.assert_not_awaited()
    mock_engine_dispose.assert_not_awaited()
