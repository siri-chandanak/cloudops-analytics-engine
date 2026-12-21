import csv
import json

from datetime import datetime, timezone
from pathlib import Path

from cloudops_analytics_engine.models import LogRecord
from cloudops_analytics_engine.parsers.base import (
    LogParser,
    ParseResult,
)


REQUIRED_FIELDS = (
    "timestamp",
    "service",
    "method",
    "endpoint",
    "status_code",
    "latency_ms",
)

TEXT_FIELDS = REQUIRED_FIELDS + ("error_code",)


def required_text(raw: dict, key: str) -> str:

    value = raw.get(key)

    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")

    return value.strip()


def record_from_mapping(raw: dict) -> LogRecord:

    timestamp = datetime.fromisoformat(
        required_text(raw, "timestamp")
    )

    if timestamp.utcoffset() is None:
        raise ValueError("Timestamp must include timezone")

    try:
        status_code = int(str(raw.get("status_code")))
    except ValueError as exc:
        raise ValueError("status_code must be an integer") from exc

    try:
        latency_ms = float(str(raw.get("latency_ms")))
    except ValueError as exc:
        raise ValueError("latency_ms must be numeric") from exc

    error_code = raw.get("error_code")

    if error_code is not None:

        if not isinstance(error_code, str):
            raise ValueError("error_code must be a string")

        error_code = error_code.strip() or None

    return LogRecord(
        timestamp=timestamp.astimezone(timezone.utc),
        service=required_text(raw, "service"),
        method=required_text(raw, "method").upper(),
        endpoint=required_text(raw, "endpoint"),
        status_code=status_code,
        latency_ms=latency_ms,
        error_code=error_code,
    )


class FileLogParser(LogParser):

    def __init__(self, path: Path) -> None:

        self.path = path

    def add_record(
        self,
        result: ParseResult,
        raw: object,
        location: str,
    ) -> None:

        try:

            if not isinstance(raw, dict):
                raise ValueError("Expected a record object")

            if None in raw:
                raise ValueError("Unexpected extra fields")

            record = record_from_mapping(raw)

            result.records.append(record)

        except (ValueError, OverflowError) as exc:
            result.issues.append(f"{location}: {exc}")

class CSVLogParser(FileLogParser):

    def parse(self) -> ParseResult:

        result = ParseResult()

        try:

            with self.path.open(
                "r",
                encoding="utf-8-sig",
                newline="",
            ) as file:

                reader = csv.DictReader(file, strict=True)

                headers = reader.fieldnames or []

                if not set(REQUIRED_FIELDS).issubset(headers):
                    result.fatal_error = (
                        "Missing required CSV columns"
                    )
                    return result

                if len(headers) != len(set(headers)):
                    result.fatal_error = "Duplicate CSV columns"
                    return result

                for row in reader:

                    self.add_record(
                        result,
                        row,
                        f"CSV line {reader.line_num}",
                    )

        except (OSError, UnicodeError, csv.Error) as exc:
            result.fatal_error = str(exc)

        return result


class JSONLogParser(FileLogParser):

    def parse(self) -> ParseResult:

        result = ParseResult()

        try:

            with self.path.open(
                "r",
                encoding="utf-8-sig",
            ) as file:

                payload = json.load(file)

            if not isinstance(payload, list):

                result.fatal_error = (
                    "JSON root must be an array"
                )

                return result

            for index, item in enumerate(payload, start=1):

                self.add_record(
                    result,
                    item,
                    f"JSON record {index}",
                )

        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            result.fatal_error = str(exc)

        return result

class TextLogParser(FileLogParser):

    def parse(self) -> ParseResult:

        result = ParseResult()

        try:

            with self.path.open(
                "r",
                encoding="utf-8-sig",
            ) as file:

                for line_number, line in enumerate(file, start=1):

                    if not line.strip():
                        continue

                    if line.lstrip().startswith("#"):
                        continue

                    values = line.rstrip("\r\n").split("|")

                    if len(values) != len(TEXT_FIELDS):

                        result.issues.append(
                            f"Text line {line_number}: "
                            "Incorrect number of fields"
                        )

                        continue

                    raw = dict(zip(TEXT_FIELDS, values))

                    self.add_record(
                        result,
                        raw,
                        f"Text line {line_number}",
                    )

        except (OSError, UnicodeError) as exc:
            result.fatal_error = str(exc)

        return result

def create_parser(path: Path) -> LogParser:

    parsers = {
        ".csv": CSVLogParser,
        ".json": JSONLogParser,
        ".txt": TextLogParser,
    }

    parser_class = parsers.get(path.suffix.lower())

    if parser_class is None:

        raise ValueError(
            f"Unsupported file format: {path.suffix}"
        )

    return parser_class(path)