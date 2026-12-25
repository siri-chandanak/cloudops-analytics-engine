import hashlib
import json

import pytest
from fastapi import HTTPException
from redis.exceptions import RedisError

from cloudops_analytics_engine import security

ANALYST_KEY = "unit-test-analyst-key"
WRITER_KEY = "unit-test-writer-key"


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


@pytest.fixture(autouse=True)
def configure_test_security(monkeypatch):

    configuration = {
        "test-analyst": {
            "sha256": hash_key(ANALYST_KEY),
            "scopes": ["analytics"],
        },
        "test-writer": {
            "sha256": hash_key(WRITER_KEY),
            "scopes": ["ingest"],
        },
    }

    monkeypatch.setenv(
        "CLOUDOPS_API_KEYS_JSON",
        json.dumps(configuration),
    )

    monkeypatch.setenv(
        "CLOUDOPS_RATE_LIMIT_ANALYTICS",
        "60",
    )

    security.load_principals.cache_clear()

    yield

    security.load_principals.cache_clear()


def test_valid_analyst_key():

    principal = security.authenticate(ANALYST_KEY)

    assert principal.name == "test-analyst"

    assert principal.scopes == frozenset({"analytics"})


def test_valid_writer_key():

    principal = security.authenticate(WRITER_KEY)

    assert principal.name == "test-writer"

    assert "ingest" in principal.scopes


def test_missing_key():

    with pytest.raises(HTTPException) as exc:
        security.authenticate(None)

    assert exc.value.status_code == 401


def test_invalid_key():

    with pytest.raises(HTTPException) as exc:
        security.authenticate("invalid-key")

    assert exc.value.status_code == 401


def test_writer_cannot_access_analytics():

    dependency = security.require_scope("analytics")

    with pytest.raises(HTTPException) as exc:
        dependency(WRITER_KEY)

    assert exc.value.status_code == 403


def test_analyst_cannot_ingest():

    dependency = security.require_scope("ingest")

    with pytest.raises(HTTPException) as exc:
        dependency(ANALYST_KEY)

    assert exc.value.status_code == 403


def test_authorized_analyst(monkeypatch):

    monkeypatch.setattr(
        security,
        "enforce_rate_limit",
        lambda name, scope: None,
    )

    dependency = security.require_scope("analytics")

    principal = dependency(ANALYST_KEY)

    assert principal.name == "test-analyst"


def test_invalid_configuration(monkeypatch):

    monkeypatch.setenv(
        "CLOUDOPS_API_KEYS_JSON",
        "invalid-json",
    )

    security.load_principals.cache_clear()

    with pytest.raises(HTTPException) as exc:
        security.authenticate(ANALYST_KEY)

    assert exc.value.status_code == 503


def test_rate_limit_allowed(monkeypatch):

    class FakeRedis:
        def eval(self, *args):
            return [1, 60]

    monkeypatch.setattr(
        security,
        "get_rate_limit_client",
        lambda: FakeRedis(),
    )

    security.enforce_rate_limit(
        "test-analyst",
        "analytics",
    )


def test_rate_limit_exceeded(monkeypatch):

    class FakeRedis:
        def eval(self, *args):
            return [61, 30]

    monkeypatch.setattr(
        security,
        "get_rate_limit_client",
        lambda: FakeRedis(),
    )

    with pytest.raises(HTTPException) as exc:
        security.enforce_rate_limit(
            "test-analyst",
            "analytics",
        )

    assert exc.value.status_code == 429

    assert exc.value.headers["Retry-After"] == "30"


def test_rate_limiter_unavailable(monkeypatch):

    class BrokenRedis:
        def eval(self, *args):

            raise RedisError("Redis unavailable")

    monkeypatch.setattr(
        security,
        "get_rate_limit_client",
        lambda: BrokenRedis(),
    )

    with pytest.raises(HTTPException) as exc:
        security.enforce_rate_limit(
            "test-analyst",
            "analytics",
        )

    assert exc.value.status_code == 503
