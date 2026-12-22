import argparse
import csv
import json
import math
import random
import sys

from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path


FIELDS = (
    "timestamp",
    "service",
    "method",
    "endpoint",
    "status_code",
    "latency_ms",
    "error_code",
)


SERVICES = (
    ("api-gateway", "GET", "/health", 80),
    ("orders-service", "GET", "/orders", 180),
    ("payments-service", "POST", "/payments", 250),
    ("inventory-service", "GET", "/inventory", 120),
    ("auth-service", "POST", "/login", 100),
)


def generate_records(
    valid_count: int,
    corrupt_count: int,
    seed: int,
) -> Iterator[dict]:

    if valid_count < 0 or corrupt_count < 0:

        raise ValueError("Record counts cannot be negative")

    rng = random.Random(seed)

    total = valid_count + corrupt_count

    start_time = datetime(
        2026,
        12,
        21,
        10,
        0,
        tzinfo=timezone.utc,
    )

    corrupt_indices = set(
        rng.sample(range(total), corrupt_count)
    )

    for index in range(total):

        service, method, endpoint, base_latency = rng.choice(
            SERVICES
        )

        probability = rng.random()

        error_code = None

        if probability < 0.02:

            status_code = 503
            error_code = "SERVICE_UNAVAILABLE"

        elif probability < 0.05:

            status_code = 500
            error_code = "DATABASE_TIMEOUT"

        elif probability < 0.08:

            status_code = 404
            error_code = "NOT_FOUND"

        elif probability < 0.10:

            status_code = 401
            error_code = "AUTH_FAILURE"

        else:

            status_code = 201 if method == "POST" else 200

        latency = rng.lognormvariate(
            math.log(base_latency),
            0.45,
        )

        if status_code >= 500:

            latency *= 2.5

        timestamp = start_time + timedelta(
            milliseconds=index * 250
        )

        row = {
            "timestamp": timestamp.isoformat().replace(
                "+00:00", "Z"
            ),
            "service": service,
            "method": method,
            "endpoint": endpoint,
            "status_code": status_code,
            "latency_ms": round(max(1.0, latency), 2),
            "error_code": error_code,
        }

        if index in corrupt_indices:

            corruption_type = index % 3

            if corruption_type == 0:

                row["status_code"] = "INVALID"

            elif corruption_type == 1:

                row["latency_ms"] = -10

            else:

                row["timestamp"] = "INVALID_TIMESTAMP"

        yield row


def write_dataset(
    path: Path,
    valid_count: int,
    corrupt_count: int,
    seed: int,
) -> None:

    extension = path.suffix.lower()

    if extension not in {".csv", ".jsonl"}:

        raise ValueError(
            "Synthetic datasets must use .csv or .jsonl"
        )

    if valid_count < 0 or corrupt_count < 0:

        raise ValueError("Record counts cannot be negative")

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    records = generate_records(
        valid_count,
        corrupt_count,
        seed,
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        if extension == ".csv":

            writer = csv.DictWriter(
                file,
                fieldnames=FIELDS,
                lineterminator="\n",
            )

            writer.writeheader()
            writer.writerows(records)

        else:

            for record in records:

                file.write(
                    json.dumps(
                        record,
                        separators=(",", ":"),
                    ) + "\n"
                )


def nonnegative_int(value: str) -> int:

    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Expected an integer"
        ) from exc

    if number < 0:

        raise argparse.ArgumentTypeError(
            "Value cannot be negative"
        )

    return number


def main() -> int:

    parser = argparse.ArgumentParser(
        description="Generate synthetic cloud telemetry",
    )

    parser.add_argument(
        "--records",
        type=nonnegative_int,
        default=10000,
        help="Number of valid records",
    )

    parser.add_argument(
        "--corrupt-records",
        type=nonnegative_int,
        default=100,
        help="Number of deliberately invalid records",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/generated/telemetry.csv"),
    )

    args = parser.parse_args()

    try:

        write_dataset(
            args.output,
            args.records,
            args.corrupt_records,
            args.seed,
        )

    except (ValueError, OSError) as exc:

        print(f"Generation failed: {exc}", file=sys.stderr)

        return 1

    print(f"Dataset: {args.output}")
    print(f"Valid records: {args.records}")
    print(f"Corrupt records: {args.corrupt_records}")
    print(f"Total records: {args.records + args.corrupt_records}")
    print(f"Random seed: {args.seed}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())