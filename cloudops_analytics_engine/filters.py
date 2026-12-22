from collections.abc import Iterable, Iterator
from datetime import datetime

from cloudops_analytics_engine.models import LogRecord


def filter_records(
    records: Iterable[LogRecord],
    *,
    services: set[str] | None = None,
    errors_only: bool = False,
    min_latency_ms: float | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
) -> Iterator[LogRecord]:

    for record in records:

        if services and record.service not in services:
            continue

        if errors_only and not record.is_error:
            continue

        if (
            min_latency_ms is not None
            and record.latency_ms < min_latency_ms
        ):
            continue

        if start is not None and record.timestamp < start:
            continue

        if end is not None and record.timestamp >= end:
            continue

        yield record