import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from cloudops_analytics_engine import security
from cloudops_analytics_engine.api import app

client = TestClient(app)


def test_liveness():

    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analytics_endpoint(sample_payload):

    response = client.post(
        "/v1/analytics",
        json={"records": sample_payload[:2]},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["metrics"]["total_requests"] == 2
    assert data["metrics"]["average_latency"] == 535.0


def test_invalid_analytics_batch(sample_payload):

    response = client.post(
        "/v1/analytics",
        json={"records": sample_payload},
    )

    assert response.status_code == 422


TEST_ANALYST_KEY = "test-http-analyst"
TEST_WRITER_KEY = "test-http-writer"


@pytest.fixture(autouse=True)
def configure_api_authentication(monkeypatch):

    configuration = {
        "test-analyst": {
            "sha256": hashlib.sha256(TEST_ANALYST_KEY.encode("utf-8")).hexdigest(),
            "scopes": ["analytics"],
        },
        "test-writer": {
            "sha256": hashlib.sha256(TEST_WRITER_KEY.encode("utf-8")).hexdigest(),
            "scopes": ["ingest"],
        },
    }

    monkeypatch.setenv(
        "CLOUDOPS_API_KEYS_JSON",
        json.dumps(configuration),
    )

    security.load_principals.cache_clear()

    monkeypatch.setattr(
        security,
        "enforce_rate_limit",
        lambda name, scope: None,
    )

    client.headers["X-API-Key"] = TEST_ANALYST_KEY

    yield

    client.headers.pop("X-API-Key", None)

    security.load_principals.cache_clear()


def test_summary_requires_api_key():

    response = client.get(
        "/v1/telemetry/summary",
        headers={"X-API-Key": ""},
    )

    assert response.status_code == 401


def test_writer_cannot_access_summary():

    response = client.get(
        "/v1/telemetry/summary",
        headers={
            "X-API-Key": TEST_WRITER_KEY,
        },
    )

    assert response.status_code == 403
