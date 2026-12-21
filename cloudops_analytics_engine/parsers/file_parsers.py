import csv
import json

from abc import abstractmethod
from collections.abc import Iterator
from pathlib import Path

from cloudops_analytics_engine.models import LogRecord
from cloudops_analytics_engine.parsers.base import (
    LogParser,
    ParseResult,
)
from cloudops_analytics_engine.parsers.normalization import (
    normalize_record,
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


class FileLogParser(LogParser):

    def __init__(self, path: Path) -> None:

        self.path = path

    def parse(self) -> ParseResult:

        result = ParseResult()

        result.records = self.iter_records(result)

        return result

    @abstractmethod
    def iter_records(
        self,
        result: ParseResult,
    ) -> Iterator[LogRecord]:

        raise NotImplementedError

class CSVLogParser(FileLogParser):

    def iter_records(
        self,
        result: ParseResult,
    ) -> Iterator[LogRecord]:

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

                    return

                if len(headers) != len(set(headers)):

                    result.fatal_error = "Duplicate CSV columns"

                    return

                for row in reader:

                    record = normalize_record(
                        row,
                        result,
                        f"CSV line {reader.line_num}",
                    )

                    if record is not None:
                        yield record

        except (OSError, UnicodeError, csv.Error) as exc:

            result.fatal_error = str(exc)

class JSONLogParser(FileLogParser):

    def iter_records(
        self,
        result: ParseResult,
    ) -> Iterator[LogRecord]:

        try:

            with self.path.open(
                "r",
                encoding="utf-8-sig",
            ) as file:

                payload = json.load(file)

            if not isinstance(payload, list):

                result.fatal_error = "JSON root must be an array"

                return

            for index, item in enumerate(payload, start=1):

                record = normalize_record(
                    item,
                    result,
                    f"JSON record {index}",
                )

                if record is not None:
                    yield record

        except (OSError, UnicodeError, json.JSONDecodeError) as exc:

            result.fatal_error = str(exc)

class JSONLinesLogParser(FileLogParser):

    def iter_records(
        self,
        result: ParseResult,
    ) -> Iterator[LogRecord]:

        try:

            with self.path.open(
                "r",
                encoding="utf-8-sig",
            ) as file:

                for line_number, line in enumerate(file, start=1):

                    if not line.strip():
                        continue

                    try:

                        raw = json.loads(line)

                    except json.JSONDecodeError:

                        result.reject(
                            f"JSONL line {line_number}: Invalid JSON"
                        )

                        continue

                    record = normalize_record(
                        raw,
                        result,
                        f"JSONL line {line_number}",
                    )

                    if record is not None:
                        yield record

        except (OSError, UnicodeError) as exc:

            result.fatal_error = str(exc)

class TextLogParser(FileLogParser):

    def iter_records(
        self,
        result: ParseResult,
    ) -> Iterator[LogRecord]:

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

                        result.reject(
                            f"Text line {line_number}: "
                            "Incorrect number of fields"
                        )

                        continue

                    raw = dict(zip(TEXT_FIELDS, values))

                    record = normalize_record(
                        raw,
                        result,
                        f"Text line {line_number}",
                    )

                    if record is not None:
                        yield record

        except (OSError, UnicodeError) as exc:

            result.fatal_error = str(exc)

def create_parser(path: Path) -> LogParser:

    parsers = {
        ".csv": CSVLogParser,
        ".json": JSONLogParser,
        ".jsonl": JSONLinesLogParser,
        ".txt": TextLogParser,
    }

    parser_class = parsers.get(path.suffix.lower())

    if parser_class is None:

        raise ValueError(
            f"Unsupported file format: {path.suffix}"
        )

    return parser_class(path)