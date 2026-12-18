
from configparser import SectionProxy
from uuid import UUID

import pytest
import asyncio

from sqlalchemy import func, select

from app.services import job_service
from tests.conftest import TestSessionLocal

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

@pytest.mark.asyncio
async def test_concurrent_identical_submissions_create_one_job(
    client,
    monkeypatch,
):
    request_data = {
        "client_id": "a1b2c3d4-e5f6-4789-8123-123456789012",
        "job_type": "SEND_EMAIL",
        "payload": {"recipient": "concurrent@example.com"},
        "idempotency_key": "concurrent-test-001",
    }

    original_find = job_service._find_existing_job

    lookup_count = 0
    both_lookups_finished = asyncio.Event()

    async def synchronized_find(db, request):
        nonlocal lookup_count

        existing = await original_find(db, request)

        lookup_count += 1

        if lookup_count == 2:
            both_lookups_finished.set()

        await both_lookups_finished.wait()

        return existing

    monkeypatch.setattr(
        job_service,
        "_find_existing_job",
        synchronized_find,
    )

    response_a, response_b = await asyncio.gather(
        client.post("/jobs", json=request_data),
        client.post("/jobs", json=request_data),
    )

    assert response_a.status_code == 202
    assert response_b.status_code == 202

    assert response_a.json()["job_id"] == response_b.json()["job_id"]

    async with TestSessionLocal() as session:
        result = await session.execute(
            select(func.count()).select_from(Job).where(
                Job.client_id == UUID(request_data["client_id"]),
                Job.idempotency_key == request_data["idempotency_key"],
            )
        )

        job_count = result.scalar_one()

    assert job_count == 1


@pytest.mark.asyncio
async def test_same_idempotency_key_for_different_clients_creates_separate_jobs(
    client,
):
    request_data = {
        "client_id": "a1b2c3d4-e5f6-4789-8123-123456789012",
        "job_type": "SEND_EMAIL",
        "payload": {"recipient": "test@example.com"},
        "idempotency_key": "client-isolation-001",
    }

    first_response = await client.post("/jobs", json=request_data)

    second_request = {
        **request_data,
        "client_id": "a1b2c3d4-e5f6-4789-8123-123456789023",
    }

    second_response = await client.post("/jobs", json=second_request)

    assert first_response.status_code == 202
    assert second_response.status_code == 202

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["status"] == "ACCEPTED"
    assert second_data["status"] == "ACCEPTED"

    assert first_data["job_id"] != second_data["job_id"]

    # Verify that the second job was persisted.
    async with TestSessionLocal() as session:
        result = await session.execute(
            select(Job).where(
                Job.id == UUID(second_data["job_id"])
            )
        )
        saved_job = result.scalar_one_or_none()

    assert saved_job is not None
    assert saved_job.client_id == UUID(second_request["client_id"])
    assert saved_job.job_type == second_request["job_type"]
    assert saved_job.payload == second_request["payload"]
    assert saved_job.idempotency_key == second_request["idempotency_key"]
    assert saved_job.status == "ACCEPTED"
