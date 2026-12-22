import pytest

from cloudops_analytics_engine.metrics import MetricsCollector
from cloudops_analytics_engine.parsers.file_parsers import (
    create_parser,
)
from scripts.generate_telemetry import write_dataset


@pytest.mark.parametrize(
    "extension",
    [".csv", ".jsonl"],
)
def test_reproducible_dataset(tmp_path, extension):

    first = tmp_path / f"first{extension}"
    second = tmp_path / f"second{extension}"

    write_dataset(
        first,
        valid_count=10000,
        corrupt_count=100,
        seed=42,
    )

    write_dataset(
        second,
        valid_count=10000,
        corrupt_count=100,
        seed=42,
    )

    assert first.read_bytes() == second.read_bytes()

    result = create_parser(first).parse()

    metrics = MetricsCollector().collect(result.records)

    assert result.fatal_error is None
    assert metrics.total_requests == 10000
    assert result.rejected_records == 100
    assert sum(metrics.service_counts.values()) == 10000
