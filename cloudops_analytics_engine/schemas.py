from datetime import timezone
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from cloudops_analytics_engine.models import LogRecord


class TelemetryInput(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    timestamp: AwareDatetime

    service: str = Field(
        min_length=1,
        max_length=100,
    )

    method: str = Field(
        min_length=1,
        max_length=16,
    )

    endpoint: str = Field(
        min_length=1,
        max_length=500,
    )

    status_code: int = Field(
        ge=100,
        le=599,
        strict=True,
    )

    latency_ms: float = Field(
        ge=0,
        allow_inf_nan=False,
    )

    error_code: str | None = Field(
        default=None,
        max_length=100,
    )

    def to_record(self) -> LogRecord:

        return LogRecord(
            timestamp=self.timestamp.astimezone(timezone.utc),
            service=self.service,
            method=self.method.upper(),
            endpoint=self.endpoint,
            status_code=self.status_code,
            latency_ms=self.latency_ms,
            error_code=self.error_code or None,
        )


class AnalyticsRequest(BaseModel):
    records: list[TelemetryInput] = Field(
        min_length=1,
        max_length=1000,
    )


class TelemetryEvent(TelemetryInput):
    event_id: UUID


class TelemetryBatch(BaseModel):
    records: list[TelemetryEvent] = Field(
        min_length=1,
        max_length=1000,
    )


class SummaryJobRequest(BaseModel):
    service: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
