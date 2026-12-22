from dataclasses import replace

import pytest

from cloudops_analytics_engine.filters import filter_records
from cloudops_analytics_engine.metrics import MetricsCollector


def test_log_record_properties(sample_records):

    successful, failed = sample_records

    assert successful.is_error is False
    assert successful.is_server_error is False

    assert failed.is_error is True
    assert failed.is_server_error is True


@pytest.mark.parametrize(
    "changes",
    [
        {"status_code": 900},
        {"latency_ms": -10},
        {"latency_ms": float("inf")},
        {"service": ""},
    ],
)
def test_invalid_log_record(sample_records, changes):

    with pytest.raises(ValueError):

        replace(sample_records[0], **changes)


def test_metrics(sample_records):

    metrics = MetricsCollector().collect(
        iter(sample_records)
    )

    assert metrics.total_requests == 2
    assert metrics.error_count == 1
    assert metrics.server_error_count == 1
    assert metrics.average_latency == pytest.approx(535.0)
    assert metrics.error_rate == pytest.approx(50.0)
    assert metrics.server_error_rate == pytest.approx(50.0)

    assert metrics.service_counts == {
        "api-gateway": 1,
        "orders-service": 1,
    }

    assert metrics.error_status_counts == {500: 1}


def test_empty_metrics():

    metrics = MetricsCollector().collect(iter([]))

    assert metrics.total_requests == 0
    assert metrics.average_latency == 0.0
    assert metrics.error_rate == 0.0


def test_service_and_error_filters(sample_records):

    result = list(
        filter_records(
            sample_records,
            services={"orders-service"},
            errors_only=True,
            min_latency_ms=900,
        )
    )

    assert result == [sample_records[1]]


def test_exclusive_end_filter(sample_records):

    result = list(
        filter_records(
            sample_records,
            end=sample_records[1].timestamp,
        )
    )

    assert result == [sample_records[0]]