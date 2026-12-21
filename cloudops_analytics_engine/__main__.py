import sys

from pathlib import Path

from cloudops_analytics_engine.metrics import MetricsCollector
from cloudops_analytics_engine.reporting import ReportGenerator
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

    path = Path(sys.argv[1])

    try:

        parser = create_parser(path)

    except ValueError as exc:

        print(f"Error: {exc}", file=sys.stderr)

        return 2

    result = parser.parse()

    if result.fatal_error:

        print(
            f"File error: {result.fatal_error}",
            file=sys.stderr,
        )

        return 1

    for issue in result.issues:

        print(f"Warning: {issue}", file=sys.stderr)

    collector = MetricsCollector()
    metrics = collector.collect(result.records)

    generator = ReportGenerator()

    print(generator.generate(metrics))
    print(f"\nRejected records: {len(result.issues)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())