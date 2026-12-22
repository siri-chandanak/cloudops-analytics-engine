from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Uuid,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TelemetryRow(Base):
    __tablename__ = "telemetry_events"

    __table_args__ = (
        CheckConstraint(
            "status_code BETWEEN 100 AND 599",
            name="ck_telemetry_status",
        ),
        CheckConstraint(
            "latency_ms >= 0 AND latency_ms < 'Infinity'::double precision",
            name="ck_telemetry_latency",
        ),
        Index(
            "ix_telemetry_service_timestamp",
            "service",
            "timestamp",
        ),
    )

    event_id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    service: Mapped[str] = mapped_column(String(100))

    method: Mapped[str] = mapped_column(String(16))

    endpoint: Mapped[str] = mapped_column(String(500))

    status_code: Mapped[int] = mapped_column(Integer)

    latency_ms: Mapped[float] = mapped_column(Float)

    error_code: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )


class TelemetryRevision(Base):
    __tablename__ = "telemetry_revision"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    version: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )
