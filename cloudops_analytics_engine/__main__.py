import sys

from pathlib import Path

from cloudops_analytics_engine.metrics import MetricsCollector
from cloudops_analytics_engine.reporting import ReportGenerator
from cloudops_analytics_engine.parsers.api_parser import APILogParser
from cloudops_analytics_engine.parsers.file_parsers import (
    create_parser,
)


def main() -> int:

    if len(sys.argv) != 2:

        print(
            "Usage: python -m cloudops_analytics_engine <file>",
            file=sys.stderr,
        )

        return 2

    source = sys.argv[1]

    try:

        if source.startswith(("http://", "https://")):

            parser = APILogParser(source)

        else:

            parser = create_parser(Path(source))

    except ValueError as exc:

        print(f"Error: {exc}", file=sys.stderr)

        return 2

    result = parser.parse()

    collector = MetricsCollector()
    metrics = collector.collect(result.records)

    for issue in result.issues:

        print(f"Warning: {issue}", file=sys.stderr)

    if result.fatal_error:

        print(
            f"File error: {result.fatal_error}",
            file=sys.stderr,
        )

        return 1

    generator = ReportGenerator()

    print(generator.generate(metrics))
    print(f"\nRejected records: {result.rejected_records}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())