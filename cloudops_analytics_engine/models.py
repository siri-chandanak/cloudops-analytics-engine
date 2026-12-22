import math
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class LogRecord:
    timestamp: datetime
    service: str
    method: str
    endpoint: str
    status_code: int
    latency_ms: float
    error_code: str | None = None

    def __post_init__(self) -> None:

        if self.timestamp.utcoffset() is None:
            raise ValueError("Timestamp must include timezone")

        if not self.service.strip():
            raise ValueError("Service cannot be empty")

        if not self.method.strip():
            raise ValueError("Method cannot be empty")

        if not self.endpoint.strip():
            raise ValueError("Endpoint cannot be empty")

        if not 100 <= self.status_code <= 599:
            raise ValueError("Invalid HTTP status code")

        if not math.isfinite(self.latency_ms):
            raise ValueError("Latency must be finite")

        if self.latency_ms < 0:
            raise ValueError("Latency cannot be negative")

    @property
    def is_error(self) -> bool:
        return 400 <= self.status_code <= 599

    @property
    def is_server_error(self) -> bool:
        return 500 <= self.status_code <= 599
