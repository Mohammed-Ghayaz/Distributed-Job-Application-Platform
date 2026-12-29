from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from common.models.job import Job
from app.services.job_service import get_job_by_id


@pytest.mark.asyncio
async def test_get_job_by_id_returns_job():
    job_id = uuid4()

    expected_job = MagicMock(spec=Job)
    expected_job.id = job_id

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = expected_job

    mock_session = AsyncMock()
    mock_session.execute.return_value = mock_result

    with patch(
        "app.services.job_service.AsyncSessionLocal"
    ) as mock_session_factory:
        mock_session_factory.return_value.__aenter__.return_value = (
            mock_session
        )

        job = await get_job_by_id(job_id)

    assert job is expected_job
    mock_session.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_job_by_id_returns_none_when_not_found():
    job_id = uuid4()

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_session = AsyncMock()
    mock_session.execute.return_value = mock_result

    with patch(
        "app.services.job_service.AsyncSessionLocal"
    ) as mock_session_factory:
        mock_session_factory.return_value.__aenter__.return_value = (
            mock_session
        )

        job = await get_job_by_id(job_id)

    assert job is None
    mock_session.execute.assert_awaited_once()