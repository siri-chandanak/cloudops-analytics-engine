from datetime import timezone

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from cloudops_analytics_engine.db_models import (
    TelemetryRevision,
    TelemetryRow,
)
from cloudops_analytics_engine.schemas import TelemetryEvent


def insert_events(
    session: Session,
    events: list[TelemetryEvent],
) -> int:

    if not events:
        return 0

    rows = []

    for event in events:
        row = event.model_dump()

        row["timestamp"] = event.timestamp.astimezone(timezone.utc)

        row["method"] = event.method.upper()

        row["error_code"] = event.error_code or None

        rows.append(row)

    statement = (
        insert(TelemetryRow)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[TelemetryRow.event_id])
        .returning(TelemetryRow.event_id)
    )

    inserted = len(session.scalars(statement).all())

    if inserted:
        session.execute(
            update(TelemetryRevision)
            .where(TelemetryRevision.id == 1)
            .values(version=TelemetryRevision.version + 1)
            .returning(TelemetryRevision.version)
        ).scalar_one()

    return inserted


def get_revision(session: Session) -> int:

    return session.execute(
        select(TelemetryRevision.version).where(TelemetryRevision.id == 1)
    ).scalar_one()


def get_summary(
    session: Session,
    service: str | None = None,
) -> dict:

    statement = select(
        func.count().label("total"),
        func.count().filter(TelemetryRow.status_code.between(400, 599)).label("errors"),
        func.count()
        .filter(TelemetryRow.status_code.between(500, 599))
        .label("server_errors"),
        func.avg(TelemetryRow.latency_ms).label("average_latency"),
        func.percentile_cont(0.50).within_group(TelemetryRow.latency_ms).label("p50"),
        func.percentile_cont(0.95).within_group(TelemetryRow.latency_ms).label("p95"),
        func.percentile_cont(0.99).within_group(TelemetryRow.latency_ms).label("p99"),
    ).select_from(TelemetryRow)

    if service is not None:
        statement = statement.where(TelemetryRow.service == service)

    row = session.execute(statement).one()

    total = int(row.total)
    errors = int(row.errors)
    server_errors = int(row.server_errors)

    return {
        "total_requests": total,
        "error_count": errors,
        "server_error_count": server_errors,
        "average_latency": float(row.average_latency or 0),
        "error_rate": errors / total * 100 if total else 0.0,
        "server_error_rate": (server_errors / total * 100 if total else 0.0),
        "latency_percentiles": {
            "P50": float(row.p50) if row.p50 is not None else None,
            "P95": float(row.p95) if row.p95 is not None else None,
            "P99": float(row.p99) if row.p99 is not None else None,
        },
    }
