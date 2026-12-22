import pytest

from cloudops_analytics_engine.analytics import AdvancedAnalytics
from cloudops_analytics_engine.charts import ChartGenerator


def test_latency_percentiles(sample_records):

    result = AdvancedAnalytics().analyze(sample_records)

    assert result.latency_percentiles == pytest.approx(
        {
            "P50": 535.0,
            "P95": 908.5,
            "P99": 941.7,
        }
    )


def test_service_summary(sample_records):

    result = AdvancedAnalytics().analyze(sample_records)

    summary = result.service_summary.set_index("service")

    assert summary.loc["orders-service", "requests"] == 1

    assert summary.loc["orders-service", "error_rate_pct"] == pytest.approx(100.0)


def test_error_frequency(sample_records):

    result = AdvancedAnalytics().analyze(sample_records)

    assert result.error_frequency.iloc[0]["error_label"] == ("DATABASE_TIMEOUT")

    assert result.error_frequency.iloc[0]["count"] == 1


def test_empty_analytics():

    result = AdvancedAnalytics().analyze([])

    assert result.latency_percentiles["P95"] is None
    assert result.service_summary.empty
    assert result.error_frequency.empty
    assert result.minute_summary.empty


def test_chart_generation(tmp_path, sample_records):

    analytics = AdvancedAnalytics().analyze(sample_records)

    paths = ChartGenerator().generate(
        analytics,
        tmp_path,
    )

    assert len(paths) == 3

    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 0

        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
