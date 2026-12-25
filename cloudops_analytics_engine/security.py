import hashlib
import json
import os
import re
import secrets
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Annotated

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader
from redis import Redis
from redis.exceptions import RedisError

# --------------------------------------------------
# API key configuration
# --------------------------------------------------

api_key_header = APIKeyHeader(
    name="X-API-Key",
    scheme_name="CloudOpsAPIKey",
    auto_error=False,
)

ALLOWED_SCOPES = {
    "ingest",
    "analytics",
}

DEFAULT_RATE_LIMITS = {
    "ingest": 120,
    "analytics": 60,
}

RATE_LIMIT_WINDOW_SECONDS = 60


# --------------------------------------------------
# Authenticated client identity
# --------------------------------------------------


@dataclass(frozen=True)
class Principal:
    name: str
    scopes: frozenset[str]
    digest: str = field(repr=False)


# --------------------------------------------------
# Load and validate configured API key hashes
# --------------------------------------------------


@lru_cache(maxsize=1)
def load_principals() -> tuple[Principal, ...]:

    try:
        raw = os.environ["CLOUDOPS_API_KEYS_JSON"]

        configuration = json.loads(raw)

        if not isinstance(configuration, dict):
            raise ValueError("Invalid key configuration")

        if not configuration:
            raise ValueError("No configured API keys")

        principals = []
        used_digests = set()

        for name, item in configuration.items():
            if not re.fullmatch(
                r"[a-zA-Z0-9_-]{1,64}",
                name,
            ):
                raise ValueError("Invalid principal name")

            if not isinstance(item, dict):
                raise ValueError("Invalid principal configuration")

            digest = item["sha256"]
            scopes = item["scopes"]

            if not isinstance(digest, str):
                raise ValueError("Invalid API key digest")

            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("Invalid API key digest")

            if not isinstance(scopes, list) or not scopes:
                raise ValueError("Invalid permission scopes")

            if not all(isinstance(scope, str) for scope in scopes):
                raise ValueError("Invalid permission scope")

            if not set(scopes).issubset(ALLOWED_SCOPES):
                raise ValueError("Unknown permission scope")

            if digest in used_digests:
                raise ValueError("Duplicate API key digest")

            used_digests.add(digest)

            principals.append(
                Principal(
                    name=name,
                    scopes=frozenset(scopes),
                    digest=digest,
                )
            )

        return tuple(principals)

    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("Invalid API key configuration") from exc


# --------------------------------------------------
# Authentication
# --------------------------------------------------


def unauthorized() -> HTTPException:

    return HTTPException(
        status_code=401,
        detail="Invalid or missing API key",
        headers={
            "WWW-Authenticate": "APIKey",
        },
    )


def authenticate(api_key: str | None) -> Principal:

    if not api_key or len(api_key) > 256:
        raise unauthorized()

    try:
        principals = load_principals()

    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable",
        ) from None

    supplied_digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()

    matched = None

    for principal in principals:
        if secrets.compare_digest(
            supplied_digest,
            principal.digest,
        ):
            matched = principal

    if matched is None:
        raise unauthorized()

    return matched


# --------------------------------------------------
# Dedicated Redis connection for rate limiting
# --------------------------------------------------


@lru_cache(maxsize=1)
def get_rate_limit_client() -> Redis:

    url = os.environ["CLOUDOPS_RATE_LIMIT_REDIS_URL"]

    return Redis.from_url(
        url,
        socket_connect_timeout=1,
        socket_timeout=1,
        decode_responses=True,
    )


# --------------------------------------------------
# Atomic Redis rate-limiting script
# --------------------------------------------------

RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])

local ttl = redis.call('TTL', KEYS[1])

if count == 1 or ttl < 0 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
    ttl = redis.call('TTL', KEYS[1])
end

return {count, ttl}
"""


def enforce_rate_limit(
    principal_name: str,
    scope: str,
) -> None:

    try:
        default_limit = DEFAULT_RATE_LIMITS[scope]

        limit = int(
            os.getenv(
                f"CLOUDOPS_RATE_LIMIT_{scope.upper()}",
                str(default_limit),
            )
        )

        if limit < 1:
            raise ValueError("Invalid rate limit")

        client = get_rate_limit_client()

        redis_key = f"cloudops:rate-limit:{principal_name}:{scope}"

        count, ttl = client.eval(
            RATE_LIMIT_SCRIPT,
            1,
            redis_key,
            RATE_LIMIT_WINDOW_SECONDS,
        )

        count = int(count)
        ttl = int(ttl)

    except (
        RedisError,
        KeyError,
        ValueError,
        TypeError,
    ):
        raise HTTPException(
            status_code=503,
            detail="Rate limiter unavailable",
        ) from None

    if count > limit:
        raise HTTPException(
            status_code=429,
            detail="Request rate limit exceeded",
            headers={
                "Retry-After": str(max(ttl, 1)),
            },
        )


# --------------------------------------------------
# Authorization dependency
# --------------------------------------------------


def require_scope(scope: str):

    if scope not in ALLOWED_SCOPES:
        raise ValueError("Unknown permission scope")

    def dependency(
        api_key: Annotated[
            str | None,
            Security(api_key_header),
        ],
    ) -> Principal:

        principal = authenticate(api_key)

        if scope not in principal.scopes:
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions",
            )

        enforce_rate_limit(
            principal.name,
            scope,
        )

        return principal

    return dependency
