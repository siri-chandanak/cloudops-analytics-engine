from dataclasses import dataclass

from cloudops_analytics_engine.models import LogRecord
from collections.abc import Iterable


@dataclass
class Metrics:

    total_requests: int
    error_count: int
    server_error_count: int
    average_latency: float
    error_rate: float
    server_error_rate: float
    service_counts: dict[str, int]
    error_status_counts: dict[int, int]


class MetricsCollector:

    def collect(self, records: Iterable[LogRecord]) -> Metrics:

        total_requests = 0
        total_latency = 0.0
        error_count = 0
        server_error_count = 0

        service_counts: dict[str, int] = {}
        error_status_counts: dict[int, int] = {}

        for record in records:

            total_requests += 1

            total_latency += record.latency_ms

            service_counts[record.service] = (
                service_counts.get(record.service, 0) + 1
            )

            if record.is_error:

                error_count += 1

                status = record.status_code

                error_status_counts[status] = (
                    error_status_counts.get(status, 0) + 1
                )

            if record.is_server_error:
                server_error_count += 1

        return Metrics(
            total_requests=total_requests,
            error_count=error_count,
            server_error_count=server_error_count,
            average_latency=(
                total_latency / total_requests
                if total_requests else 0.0
            ),
            error_rate=(
                error_count / total_requests * 100
                if total_requests else 0.0
            ),
            server_error_rate=(
                server_error_count / total_requests * 100
                if total_requests else 0.0
            ),
            service_counts=service_counts,
            error_status_counts=error_status_counts,
        )