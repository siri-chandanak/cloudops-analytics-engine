import argparse
import math
import sys

from datetime import datetime, timezone
from pathlib import Path

from cloudops_analytics_engine.analytics import AdvancedAnalytics
from cloudops_analytics_engine.charts import ChartGenerator
from cloudops_analytics_engine.filters import filter_records
from cloudops_analytics_engine.metrics import MetricsCollector
from cloudops_analytics_engine.reporting import (
    ReportGenerator,
    generate_advanced_report,
)
from cloudops_analytics_engine.parsers.api_parser import APILogParser
from cloudops_analytics_engine.parsers.file_parsers import create_parser


def nonnegative_float(value: str) -> float:

    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Expected a numeric value"
        ) from exc

    if not math.isfinite(number) or number < 0:

        raise argparse.ArgumentTypeError(
            "Value must be finite and nonnegative"
        )

    return number


def parse_timestamp(value: str) -> datetime:

    try:

        timestamp = datetime.fromisoformat(value)

    except ValueError as exc:

        raise argparse.ArgumentTypeError(
            "Expected an ISO 8601 timestamp"
        ) from exc

    if timestamp.utcoffset() is None:

        raise argparse.ArgumentTypeError(
            "Timestamp must include a timezone"
        )

    return timestamp.astimezone(timezone.utc)


def build_parser() -> argparse.ArgumentParser:

    parser = argparse.ArgumentParser(
        prog="cloudops-analytics-engine",
        description="Analyze cloud application telemetry",
    )

    parser.add_argument(
        "source",
        help="Local telemetry file or HTTP API URL",
    )

    parser.add_argument(
        "--analytics",
        action="store_true",
        help="Enable advanced analytics",
    )

    parser.add_argument(
        "--charts",
        action="store_true",
        help="Generate analytics charts",
    )

    parser.add_argument(
        "--service",
        action="append",
        default=[],
        help="Filter by service; may be specified multiple times",
    )

    parser.add_argument(
        "--errors-only",
        action="store_true",
        help="Include only HTTP error responses",
    )

    parser.add_argument(
        "--min-latency",
        type=nonnegative_float,
        help="Minimum latency in milliseconds",
    )

    parser.add_argument(
        "--start",
        type=parse_timestamp,
        help="Inclusive starting timestamp",
    )

    parser.add_argument(
        "--end",
        type=parse_timestamp,
        help="Exclusive ending timestamp",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for generated reports and charts",
    )

    parser.add_argument(
        "--save-report",
        action="store_true",
        help="Save the summary report",
    )

    return parser


def main(argv: list[str] | None = None) -> int:

    argument_parser = build_parser()
    args = argument_parser.parse_args(argv)

    if (
        args.start is not None
        and args.end is not None
        and args.start >= args.end
    ):
        argument_parser.error("--start must precede --end")

    output_dir = args.output_dir or Path("output")

    try:

        if args.source.startswith(("http://", "https://")):

            parser = APILogParser(args.source)

        else:

            parser = create_parser(Path(args.source))

    except ValueError as exc:

        print(f"Error: {exc}", file=sys.stderr)

        return 2

    result = parser.parse()

    filtered = filter_records(
        result.records,
        services=set(args.service),
        errors_only=args.errors_only,
        min_latency_ms=args.min_latency,
        start=args.start,
        end=args.end,
    )

    advanced = args.analytics or args.charts

    records = list(filtered) if advanced else filtered

    metrics = MetricsCollector().collect(records)

    for issue in result.issues:
        print(f"Warning: {issue}", file=sys.stderr)

    if result.fatal_error:

        print(
            f"Source error: {result.fatal_error}",
            file=sys.stderr,
        )

        return 1

    report = ReportGenerator().generate(metrics)

    report += (
        f"\n\nRejected records (entire source): "
        f"{result.rejected_records}"
    )

    if advanced:

        analytics = AdvancedAnalytics().analyze(records)

        report += "\n" + generate_advanced_report(analytics)

    print(report)

    try:

        if args.save_report:

            report_dir = output_dir / "reports"

            report_dir.mkdir(
                parents=True,
                exist_ok=True,
            )

            report_path = report_dir / "summary.txt"

            report_path.write_text(
                report + "\n",
                encoding="utf-8",
            )

            print(f"\nReport saved: {report_path}")

        if args.charts:

            paths = ChartGenerator().generate(
                analytics,
                output_dir / "charts",
            )

            print("\nGenerated charts:")

            for path in paths:
                print(path)

    except OSError as exc:

        print(f"Output error: {exc}", file=sys.stderr)

        return 1

    return 0