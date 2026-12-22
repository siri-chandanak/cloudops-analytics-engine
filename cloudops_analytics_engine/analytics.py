from collections.abc import Iterable
from dataclasses import dataclass

import pandas as pd

from cloudops_analytics_engine.models import LogRecord


@dataclass
class AnalyticsResult:
    latency_percentiles: dict[str, float | None]
    service_summary: pd.DataFrame
    error_frequency: pd.DataFrame
    minute_summary: pd.DataFrame


class AdvancedAnalytics:
    def build_dataframe(
        self,
        records: Iterable[LogRecord],
    ) -> pd.DataFrame:

        rows = (
            {
                "timestamp": record.timestamp,
                "service": record.service,
                "method": record.method,
                "endpoint": record.endpoint,
                "status_code": record.status_code,
                "latency_ms": record.latency_ms,
                "error_code": record.error_code,
            }
            for record in records
        )

        frame = pd.DataFrame.from_records(
            rows,
            columns=[
                "timestamp",
                "service",
                "method",
                "endpoint",
                "status_code",
                "latency_ms",
                "error_code",
            ],
        )

        frame["timestamp"] = pd.to_datetime(
            frame["timestamp"],
            utc=True,
        )

        frame["status_code"] = frame["status_code"].astype(int)

        frame["latency_ms"] = frame["latency_ms"].astype(float)

        frame["is_error"] = frame["status_code"].between(400, 599)

        return frame

    def calculate_percentiles(
        self,
        frame: pd.DataFrame,
    ) -> dict[str, float | None]:

        if frame.empty:
            return {
                "P50": None,
                "P95": None,
                "P99": None,
            }

        return {
            "P50": float(frame["latency_ms"].quantile(0.50)),
            "P95": float(frame["latency_ms"].quantile(0.95)),
            "P99": float(frame["latency_ms"].quantile(0.99)),
        }

    def calculate_service_summary(
        self,
        frame: pd.DataFrame,
    ) -> pd.DataFrame:

        summary = (
            frame.groupby("service")
            .agg(
                requests=("latency_ms", "size"),
                errors=("is_error", "sum"),
                average_latency_ms=("latency_ms", "mean"),
                p95_latency_ms=(
                    "latency_ms",
                    lambda values: values.quantile(0.95),
                ),
            )
            .reset_index()
        )

        summary["error_rate_pct"] = summary["errors"] / summary["requests"] * 100

        return summary

    def calculate_error_frequency(
        self,
        frame: pd.DataFrame,
    ) -> pd.DataFrame:

        errors = frame.loc[frame["is_error"]].copy()

        errors["error_label"] = errors["error_code"].fillna(
            "HTTP_" + errors["status_code"].astype(str)
        )

        return (
            errors.groupby("error_label")
            .size()
            .rename("count")
            .reset_index()
            .sort_values(
                ["count", "error_label"],
                ascending=[False, True],
                ignore_index=True,
            )
        )

    def calculate_minute_summary(
        self,
        frame: pd.DataFrame,
    ) -> pd.DataFrame:

        frame = frame.assign(minute=frame["timestamp"].dt.floor("min"))

        return (
            frame.groupby("minute")
            .agg(
                requests=("latency_ms", "size"),
                average_latency_ms=("latency_ms", "mean"),
                p95_latency_ms=(
                    "latency_ms",
                    lambda values: values.quantile(0.95),
                ),
            )
            .reset_index()
        )

    def analyze(
        self,
        records: Iterable[LogRecord],
    ) -> AnalyticsResult:

        frame = self.build_dataframe(records)

        return AnalyticsResult(
            latency_percentiles=self.calculate_percentiles(frame),
            service_summary=self.calculate_service_summary(frame),
            error_frequency=self.calculate_error_frequency(frame),
            minute_summary=self.calculate_minute_summary(frame),
        )
