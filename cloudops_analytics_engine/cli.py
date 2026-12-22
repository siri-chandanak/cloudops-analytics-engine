import argparse
import math
import sys
import logging

from cloudops_analytics_engine.config import Settings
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

logger = logging.getLogger(__name__)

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

    parser.add_argument(
        "--log-level",
        choices=[
            "DEBUG",
            "INFO",
            "WARNING",
            "ERROR",
            "CRITICAL",
        ],
        help="Override the configured logging level",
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

    try:

        settings = Settings.from_env()

    except ValueError as exc:

        print(f"Configuration error: {exc}", file=sys.stderr)

        return 2

    logging.basicConfig(
        level=args.log_level or settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )

    output_dir = args.output_dir or settings.output_dir

    try:

        if args.source.startswith(("http://", "https://")):

            parser = APILogParser(
                args.source,
                connect_timeout=settings.api_connect_timeout,
                read_timeout=settings.api_read_timeout,
                retries=settings.api_retries,
            )

        else:

            parser = create_parser(Path(args.source))

    except ValueError as exc:

        # print(f"Error: {exc}", file=sys.stderr)
        logger.error("Invalid source: %s", exc)

        return 2

    logger.info(
        "Processing telemetry from %s",
        "REST API"
        if args.source.startswith(("http://", "https://"))
        else "local file",
    )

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
        # print(f"Warning: {issue}", file=sys.stderr)
        logger.warning("%s", issue)

    if result.rejected_records > len(result.issues):

        logger.warning(
            "%d additional rejected-record messages omitted",
            result.rejected_records - len(result.issues),
        )

    # Check source errors after consuming the generator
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

    # Generate advanced analytics if requested
    analytics = None

    if advanced:

        logger.info("Calculating advanced analytics")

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

        if args.charts and analytics is not None:

            logger.info("Generating analytics charts")

            paths = ChartGenerator().generate(
                analytics,
                output_dir / "charts",
            )

            # print("\nGenerated charts:")

            for path in paths:
                # print(path)
                logger.info("Chart generated: %s", path)

    except OSError as exc:

        # print(f"Output error: {exc}", file=sys.stderr)
        logger.error("Output error: %s", exc)

        return 1

    logger.info(
        "Analytics completed: %d selected requests, "
        "%d rejected records",
        metrics.total_requests,
        result.rejected_records,
    )

    return 0