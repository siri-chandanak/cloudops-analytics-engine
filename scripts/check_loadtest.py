import argparse
import csv
import math
from pathlib import Path

def main() -> int:

    parser = argparse.ArgumentParser(
        description="Validate Locust benchmark results"
    )

    parser.add_argument(
        "stats_file",
        type=Path,
    )

    parser.add_argument(
        "--name",
        default="Aggregated",
    )

    parser.add_argument(
        "--max-p95-ms",
        type=float,
        default=500,
    )

    parser.add_argument(
        "--max-failure-percent",
        type=float,
        default=1.0,
    )

    parser.add_argument(
        "--min-requests",
        type=int,
        default=50,
    )

    args = parser.parse_args()

    if not args.stats_file.is_file():

        print(
            f"Statistics file not found: {args.stats_file}"
        )

        return 1

    with args.stats_file.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        rows = csv.DictReader(file)

        result = next(
            (
                row for row in rows
                if row["Name"] == args.name
            ),
            None,
        )

    if result is None:

        print(
            f"No statistics found for: {args.name}"
        )

        return 1

    try:

        requests = int(result["Request Count"])

        failures = int(result["Failure Count"])

        p95 = float(result["95%"])

    except (KeyError, ValueError, TypeError):

        print("Invalid or incomplete statistics")

        return 1

    if requests == 0 or not math.isfinite(p95):

        print("No valid benchmark requests")

        return 1

    failure_percent = (
        failures / requests
    ) * 100

    print(f"Workload: {args.name}")
    print(f"Requests: {requests}")
    print(f"Failures: {failures}")
    print(f"Failure rate: {failure_percent:.2f}%")
    print(f"P95 latency: {p95:.2f} ms")

    violations = []

    if requests < args.min_requests:

        violations.append(
            "Insufficient number of requests"
        )

    if p95 > args.max_p95_ms:

        violations.append(
            "P95 latency exceeded threshold"
        )

    if failure_percent > args.max_failure_percent:

        violations.append(
            "Failure rate exceeded threshold"
        )

    if violations:

        print("\nPERFORMANCE CHECK FAILED")

        for violation in violations:

            print(f"- {violation}")

        return 1

    print("\nPERFORMANCE CHECK PASSED")

    return 0

if __name__ == "__main__":
    raise SystemExit(main())