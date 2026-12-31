from types import SimpleNamespace
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.db.listener import listen_for_accepted_jobs


@pytest.mark.asyncio
async def test_listener_processes_accepted_job():
    job_id = uuid4()
    client_id = uuid4()

    notification = SimpleNamespace(payload=str(job_id))

    job = SimpleNamespace(
        id=job_id,
        job_type="test_job",
        payload={"message": "hello"},
        client_id=client_id,
        status="ACCEPTED",
    )

    async def notification_stream():
        yield notification

    mock_conn = MagicMock()
    mock_conn.execute = AsyncMock()
    mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_conn.__aexit__ = AsyncMock(return_value=None)
    mock_conn.notifies = MagicMock(
        return_value=notification_stream()
    )

    with (
        patch(
            "app.db.listener.psycopg.AsyncConnection.connect",
            new_callable=AsyncMock,
            return_value=mock_conn,
        ),
        patch(
            "app.db.listener.get_job_by_id",
            new_callable=AsyncMock,
            return_value=job,
        ) as mock_get_job,
        patch(
            "app.db.listener.publish_job",
            new_callable=AsyncMock,
        ) as mock_publish_job,
        patch(
            "app.db.listener.mark_job_queued",
            new_callable=AsyncMock,
            return_value=True,
        ) as mock_mark_queued,
    ):
        await listen_for_accepted_jobs()

    mock_get_job.assert_awaited_once_with(job_id)

    mock_publish_job.assert_awaited_once_with(
        job.id,
        job.job_type,
        job.payload,
        job.client_id,
    )

    mock_mark_queued.assert_awaited_once_with(job.id)


@pytest.mark.asyncio
async def test_listener_skips_job_when_not_found():
    job_id = uuid4()

    notification = SimpleNamespace(payload=str(job_id))

    async def notification_stream():
        yield notification

    mock_conn = MagicMock()
    mock_conn.execute = AsyncMock()
    mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_conn.__aexit__ = AsyncMock(return_value=None)
    mock_conn.notifies = MagicMock(
        return_value=notification_stream()
    )

    with (
        patch(
            "app.db.listener.psycopg.AsyncConnection.connect",
            new_callable=AsyncMock,
            return_value=mock_conn,
        ),
        patch(
            "app.db.listener.get_job_by_id",
            new_callable=AsyncMock,
            return_value=None,
        ) as mock_get_job,
        patch(
            "app.db.listener.publish_job",
            new_callable=AsyncMock,
        ) as mock_publish_job,
        patch(
            "app.db.listener.mark_job_queued",
            new_callable=AsyncMock,
        ) as mock_mark_queued,
    ):
        await listen_for_accepted_jobs()

    mock_get_job.assert_awaited_once_with(job_id)
    mock_publish_job.assert_not_awaited()
    mock_mark_queued.assert_not_awaited()


@pytest.mark.asyncio
async def test_listener_skips_job_when_status_is_not_accepted():
    job_id = uuid4()
    client_id = uuid4()

    notification = SimpleNamespace(payload=str(job_id))

    job = SimpleNamespace(
        id=job_id,
        job_type="test_job",
        payload={"message": "hello"},
        client_id=client_id,
        status="QUEUED",
    )

    async def notification_stream():
        yield notification

    mock_conn = MagicMock()
    mock_conn.execute = AsyncMock()
    mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_conn.__aexit__ = AsyncMock(return_value=None)
    mock_conn.notifies = MagicMock(
        return_value=notification_stream()
    )

    with (
        patch(
            "app.db.listener.psycopg.AsyncConnection.connect",
            new_callable=AsyncMock,
            return_value=mock_conn,
        ),
        patch(
            "app.db.listener.get_job_by_id",
            new_callable=AsyncMock,
            return_value=job,
        ) as mock_get_job,
        patch(
            "app.db.listener.publish_job",
            new_callable=AsyncMock,
        ) as mock_publish_job,
        patch(
            "app.db.listener.mark_job_queued",
            new_callable=AsyncMock,
            return_value=True,
        ) as mock_mark_queued,
    ):
        await listen_for_accepted_jobs()

    mock_get_job.assert_awaited_once_with(job_id)

    mock_publish_job.assert_not_awaited()
    mock_mark_queued.assert_not_awaited()


@pytest.mark.asyncio
async def test_listener_does_not_mark_job_queued_when_publish_fails():
    job_id = uuid4()
    client_id = uuid4()

    notification = SimpleNamespace(payload=str(job_id))

    job = SimpleNamespace(
        id=job_id,
        job_type="test_job",
        payload={"message": "hello"},
        client_id=client_id,
        status="ACCEPTED",
    )

    async def notification_stream():
        yield notification

    mock_conn = MagicMock()
    mock_conn.execute = AsyncMock()
    mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_conn.__aexit__ = AsyncMock(return_value=None)
    mock_conn.notifies = MagicMock(
        return_value=notification_stream()
    )

    with (
        patch(
            "app.db.listener.psycopg.AsyncConnection.connect",
            new_callable=AsyncMock,
            return_value=mock_conn,
        ),
        patch(
            "app.db.listener.get_job_by_id",
            new_callable=AsyncMock,
            return_value=job,
        ) as mock_get_job,
        patch(
            "app.db.listener.publish_job",
            new_callable=AsyncMock,
            side_effect=RuntimeError("RabbitMQ unavailable")
        ) as mock_publish_job,
        patch(
            "app.db.listener.mark_job_queued",
            new_callable=AsyncMock,
            return_value=True,
        ) as mock_mark_queued,
    ):
        await listen_for_accepted_jobs()

    mock_get_job.assert_awaited_once_with(job_id)

    mock_publish_job.assert_awaited_once_with(
        job.id,
        job.job_type,
        job.payload,
        job.client_id,
    )

    mock_mark_queued.assert_not_awaited()


@pytest.mark.asyncio
async def test_listener_handles_status_update_failure():
    job_id = uuid4()

    notification = SimpleNamespace(payload=str(job_id))

    job = SimpleNamespace(
        id=job_id,
        job_type="test_job",
        payload={"message": "hello"},
        client_id=uuid4(),
        status="ACCEPTED",
    )

    async def notification_stream():
        yield notification

    mock_conn = MagicMock()
    mock_conn.execute = AsyncMock()
    mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_conn.__aexit__ = AsyncMock(return_value=None)
    mock_conn.notifies = MagicMock(
        return_value=notification_stream()
    )

    with (
        patch(
            "app.db.listener.psycopg.AsyncConnection.connect",
            new_callable=AsyncMock,
            return_value=mock_conn,
        ),
        patch(
            "app.db.listener.get_job_by_id",
            new_callable=AsyncMock,
            return_value=job,
        ) as mock_get_job,
        patch(
            "app.db.listener.publish_job",
            new_callable=AsyncMock,
        ) as mock_publish_job,
        patch(
            "app.db.listener.mark_job_queued",
            new_callable=AsyncMock,
            side_effect=RuntimeError("Database update failed"),
        ) as mock_mark_queued,
    ):
        await listen_for_accepted_jobs()

    mock_get_job.assert_awaited_once_with(job_id)
    mock_publish_job.assert_awaited_once()
    mock_mark_queued.assert_awaited_once_with(job.id)


@pytest.mark.asyncio
async def test_listener_skips_invalid_uuid_notification():
    notification = SimpleNamespace(payload="not-a-valid-uuid")

    async def notification_stream():
        yield notification

    mock_conn = MagicMock()
    mock_conn.execute = AsyncMock()
    mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_conn.__aexit__ = AsyncMock(return_value=None)
    mock_conn.notifies = MagicMock(
        return_value=notification_stream()
    )

    with (
        patch(
            "app.db.listener.psycopg.AsyncConnection.connect",
            new_callable=AsyncMock,
            return_value=mock_conn,
        ),
        patch(
            "app.db.listener.get_job_by_id",
            new_callable=AsyncMock,
        ) as mock_get_job,
        patch(
            "app.db.listener.publish_job",
            new_callable=AsyncMock,
        ) as mock_publish_job,
        patch(
            "app.db.listener.mark_job_queued",
            new_callable=AsyncMock,
        ) as mock_mark_queued,
    ):
        await listen_for_accepted_jobs()

    mock_get_job.assert_not_awaited()
    mock_publish_job.assert_not_awaited()
    mock_mark_queued.assert_not_awaited()


@pytest.mark.asyncio
async def test_listener_raises_when_postgres_connection_fails():
    with patch(
        "app.db.listener.psycopg.AsyncConnection.connect",
        new_callable=AsyncMock,
        side_effect=RuntimeError("PostgreSQL unavailable"),
    ):
        with pytest.raises(RuntimeError, match="PostgreSQL unavailable"):
            await listen_for_accepted_jobs()


@pytest.mark.asyncio
async def test_run_listener_retries_after_failure():
    from app.db.listener import run_listener

    with (
        patch(
            "app.db.listener.listen_for_accepted_jobs",
            new_callable=AsyncMock,
            side_effect=[
                RuntimeError("PostgreSQL disconnected"),
                RuntimeError("PostgreSQL disconnected"),
                asyncio.CancelledError(),
            ],
        ) as mock_listener,
        patch(
            "app.db.listener.asyncio.sleep",
            new_callable=AsyncMock,
        ) as mock_sleep,
    ):
        with pytest.raises(asyncio.CancelledError):
            await run_listener()

    assert mock_listener.await_count == 3
    mock_sleep.assert_awaited_with(5)