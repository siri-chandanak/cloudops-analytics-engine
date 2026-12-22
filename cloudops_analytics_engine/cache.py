import hashlib
import json
import logging
import os
from functools import lru_cache

from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry
from sqlalchemy.orm import Session

from cloudops_analytics_engine.db import get_engine
from cloudops_analytics_engine.repository import (
    get_revision,
    get_summary,
)

logger = logging.getLogger(__name__)


@lru_cache
def get_cache_client() -> Redis | None:

    url = os.getenv("CLOUDOPS_REDIS_URL")

    if not url:
        return None

    return Redis.from_url(
        url,
        decode_responses=True,
        socket_connect_timeout=0.5,
        socket_timeout=0.5,
        retry=Retry(NoBackoff(), 0),
    )


def cache_ttl() -> int:

    try:
        ttl = int(
            os.getenv(
                "CLOUDOPS_CACHE_TTL_SECONDS",
                "60",
            )
        )

        if not 1 <= ttl <= 3600:
            raise ValueError("Invalid cache TTL")

        return ttl

    except ValueError:
        logger.warning("Invalid cache TTL; using 60 seconds")

        return 60


def summary_cache_key(
    revision: int,
    service: str | None,
) -> str:

    filters = json.dumps(
        {"service": service},
        sort_keys=True,
    )

    digest = hashlib.sha256(filters.encode("utf-8")).hexdigest()

    return f"cloudops:summary:v{revision}:{digest}"


def cached_summary(
    service: str | None = None,
) -> tuple[dict, str]:

    try:
        client = get_cache_client()

    except (RedisError, ValueError):
        logger.warning("Redis configuration unavailable")

        client = None

    cache_status = "MISS" if client is not None else "BYPASS"

    with (
        get_engine()
        .connect()
        .execution_options(isolation_level="REPEATABLE READ") as connection
    ):
        with Session(bind=connection) as session:
            revision = get_revision(session)

            key = summary_cache_key(
                revision,
                service,
            )

            if client is not None:
                try:
                    cached = client.get(key)

                    if cached is not None:
                        decoded = json.loads(cached)

                        if isinstance(decoded, dict):
                            return decoded, "HIT"

                except (RedisError, ValueError):
                    logger.warning("Redis read failed; using PostgreSQL")

                    client = None

                    cache_status = "BYPASS"

            summary = get_summary(
                session,
                service,
            )

    if client is not None:
        try:
            client.set(
                key,
                json.dumps(summary),
                ex=cache_ttl(),
            )

        except RedisError:
            logger.warning("Redis write failed; returning database results")

            cache_status = "BYPASS"

    return summary, cache_status
