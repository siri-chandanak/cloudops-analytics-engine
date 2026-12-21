from datetime import datetime, timezone

from cloudops_analytics_engine.models import LogRecord
from cloudops_analytics_engine.metrics import MetricsCollector
from cloudops_analytics_engine.reporting import ReportGenerator
from cloudops_analytics_engine.parsers.base import InMemoryLogParser


def main() -> None:

    timestamp = datetime(
        2026, 12, 21, 10, 0,
        tzinfo=timezone.utc,
    )

    records = [
        LogRecord(
            timestamp, "api-gateway", "GET", "/health",
            200, 120,
        ),
        LogRecord(
            timestamp, "orders-service", "POST", "/orders",
            201, 80,
        ),
        LogRecord(
            timestamp, "orders-service", "GET", "/orders",
            500, 950, "DATABASE_TIMEOUT",
        ),
        LogRecord(
            timestamp, "payments-service", "POST", "/payments",
            503, 410, "SERVICE_UNAVAILABLE",
        ),
        LogRecord(
            timestamp, "api-gateway", "GET", "/products/123",
            404, 240, "NOT_FOUND",
        ),
    ]

    parser = InMemoryLogParser(records)
    result = parser.parse()

    collector = MetricsCollector()
    metrics = collector.collect(result.records)

    generator = ReportGenerator()
    report = generator.generate(metrics)

    print(report)


if __name__ == "__main__":
    main()