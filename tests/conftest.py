from dataclasses import asdict
from datetime import datetime, timezone

import pytest

from cloudops_analytics_engine.models import LogRecord


@pytest.fixture
def sample_records() -> list[LogRecord]:

    return [
        LogRecord(
            datetime(2026, 12, 21, 10, 0, tzinfo=timezone.utc),
            "api-gateway",
            "GET",
            "/health",
            200,
            120,
        ),
        LogRecord(
            datetime(2026, 12, 21, 10, 1, tzinfo=timezone.utc),
            "orders-service",
            "GET",
            "/orders",
            500,
            950,
            "DATABASE_TIMEOUT",
        ),
    ]


@pytest.fixture
def sample_payload(sample_records) -> list[dict]:

    payload = []

    for record in sample_records:
        row = asdict(record)

        row["timestamp"] = record.timestamp.isoformat()

        payload.append(row)

    payload.append(
        {
            **payload[1],
            "status_code": "INVALID",
        }
    )

    return payload
