from datetime import datetime, timezone

from cloudops_analytics_engine.models import LogRecord
from cloudops_analytics_engine.parsers.base import ParseResult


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


def normalize_record(
    raw: object,
    result: ParseResult,
    location: str,
) -> LogRecord | None:

    try:

        if not isinstance(raw, dict):
            raise ValueError("Expected a record object")

        if None in raw:
            raise ValueError("Unexpected extra fields")

        return record_from_mapping(raw)

    except (ValueError, OverflowError) as exc:

        result.reject(f"{location}: {exc}")

        return None