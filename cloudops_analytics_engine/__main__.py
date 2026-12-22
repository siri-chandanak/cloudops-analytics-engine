import sys

from pathlib import Path

from cloudops_analytics_engine.analytics import AdvancedAnalytics
from cloudops_analytics_engine.metrics import MetricsCollector
from cloudops_analytics_engine.reporting import (
    ReportGenerator,
    generate_advanced_report,
)
from cloudops_analytics_engine.parsers.api_parser import APILogParser
from cloudops_analytics_engine.parsers.file_parsers import (
    create_parser,
)
from cloudops_analytics_engine.charts import ChartGenerator

def main() -> int:

    args = sys.argv[1:]

    if len(args) not in (1, 2) or (
        len(args) == 2 and args[1] not in (
            "--analytics",
            "--charts",
        )
    ):
        print(
            "Usage: python -m cloudops_analytics_engine "
            "<file-or-url> [--analytics|--charts]",
            file=sys.stderr,
        )

        return 2

    source = args[0]
    mode = args[1] if len(args) == 2 else None

    try:

        if source.startswith(("http://", "https://")):

            parser = APILogParser(source)

        else:

            parser = create_parser(Path(source))

    except ValueError as exc:

        print(f"Error: {exc}", file=sys.stderr)

        return 2

    result = parser.parse()

    records = (
        list(result.records)
        if mode is not None
        else result.records
    )

    metrics = MetricsCollector().collect(records)

    for issue in result.issues:
        print(f"Warning: {issue}", file=sys.stderr)

    if result.fatal_error:

        print(
            f"Source error: {result.fatal_error}",
            file=sys.stderr,
        )

        return 1

    print(ReportGenerator().generate(metrics))

    print(f"\nRejected records: {result.rejected_records}")

    if mode is not None:

        analytics = AdvancedAnalytics().analyze(records)

        print(generate_advanced_report(analytics))

        if mode == "--charts":

            try:

                paths = ChartGenerator().generate(
                    analytics,
                    Path("output/charts"),
                )

            except OSError as exc:

                print(
                    f"Chart generation failed: {exc}",
                    file=sys.stderr,
                )

                return 1

            print("\nGenerated charts:")

            for path in paths:
                print(path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())