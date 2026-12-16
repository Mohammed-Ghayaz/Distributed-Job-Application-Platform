
from uuid import UUID

import pytest
from sqlalchemy import select

from app.models import Job


@pytest.mark.asyncio
async def test_submit_job_persists_to_database(client):
    request_data = {
        "client_id": "a1b2c3d4-e5f6-4789-8123-123456789012",
        "job_type": "SEND_EMAIL",
        "payload": {
            "recipient": "test@example.com",
            "subject": "Integration test",
        },
        "idempotency_key": "integration-test-001",
    }

    response = await client.post("/jobs", json=request_data)

    assert response.status_code == 202

    response_data = response.json()

    assert response_data["status"] == "ACCEPTED"
    assert UUID(response_data["job_id"])

    # Verify that the job was actually persisted.
    from tests.conftest import TestSessionLocal

    async with TestSessionLocal() as session:
        result = await session.execute(
            select(Job).where(
                Job.id == UUID(response_data["job_id"])
            )
        )
        saved_job = result.scalar_one_or_none()

    assert saved_job is not None
    assert saved_job.client_id == UUID(request_data["client_id"])
    assert saved_job.job_type == request_data["job_type"]
    assert saved_job.payload == request_data["payload"]
    assert saved_job.idempotency_key == request_data["idempotency_key"]
    assert saved_job.status == "ACCEPTED"



@pytest.mark.asyncio
async def test_identical_submission_returns_existing_job(client):
    request_data = {
        "client_id": "a1b2c3d4-e5f6-4789-8123-123456789012",
        "job_type": "SEND_EMAIL",
        "payload": {"recipient": "test@example.com"},
        "idempotency_key": "replay-test-001",
    }

    first_response = await client.post("/jobs", json=request_data)
    second_response = await client.post("/jobs", json=request_data)

    assert first_response.status_code == 202
    assert second_response.status_code == 202

    assert (
        first_response.json()["job_id"]
        == second_response.json()["job_id"]
    )


@pytest.mark.asyncio
async def test_same_key_with_different_payload_returns_conflict(client):
    request_data = {
        "client_id": "a1b2c3d4-e5f6-4789-8123-123456789012",
        "job_type": "SEND_EMAIL",
        "payload": {"recipient": "first@example.com"},
        "idempotency_key": "payload-conflict-001",
    }

    await client.post("/jobs", json=request_data)

    conflicting_request = {
        **request_data,
        "payload": {"recipient": "second@example.com"},
    }

    response = await client.post("/jobs", json=conflicting_request)

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_same_key_with_different_job_type_returns_conflict(client):
    request_data = {
        "client_id": "a1b2c3d4-e5f6-4789-8123-123456789012",
        "job_type": "SEND_EMAIL",
        "payload": {"recipient": "test@example.com"},
        "idempotency_key": "type-conflict-001",
    }

    await client.post("/jobs", json=request_data)

    conflicting_request = {
        **request_data,
        "job_type": "GENERATE_REPORT",
    }

    response = await client.post("/jobs", json=conflicting_request)

    assert response.status_code == 409


