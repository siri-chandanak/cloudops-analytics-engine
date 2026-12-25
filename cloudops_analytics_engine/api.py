from dataclasses import asdict
from typing import Annotated
from uuid import UUID

from confluent_kafka import KafkaException
from fastapi import Depends, FastAPI, HTTPException, Query, Response
from opentelemetry import trace
from opentelemetry.trace import SpanKind
from sqlalchemy.exc import SQLAlchemyError

from cloudops_analytics_engine.analytics import AdvancedAnalytics
from cloudops_analytics_engine.cache import cached_summary
from cloudops_analytics_engine.db import get_session_factory
from cloudops_analytics_engine.jobs import create_job, get_job
from cloudops_analytics_engine.kafka_client import (
    TELEMETRY_TOPIC,
    publish_messages,
)
from cloudops_analytics_engine.metrics import MetricsCollector
from cloudops_analytics_engine.observability import (
    KAFKA_PUBLISHED,
    configure_api,
    record_cache_lookup,
    record_ingestion,
)
from cloudops_analytics_engine.repository import (
    get_revision,
    insert_events,
)
from cloudops_analytics_engine.schemas import (
    AnalyticsRequest,
    SummaryJobRequest,
    TelemetryBatch,
)
from cloudops_analytics_engine.security import (
    Principal,
    require_scope,
)

app = FastAPI(
    title="CloudOps Analytics Engine",
    version="3.1.0-dev",
    description="Secure cloud telemetry ingestion and analytics API",
)


# --------------------------------------------------
# Security dependencies
# --------------------------------------------------

require_ingestion = require_scope("ingest")

require_analytics = require_scope("analytics")

AnalyticsPrincipal = Annotated[
    Principal,
    Depends(require_analytics),
]


# --------------------------------------------------
# Health endpoints
# --------------------------------------------------


@app.get("/health/live")
def liveness() -> dict:

    return {"status": "ok"}


@app.get("/health/ready")
def readiness() -> dict:

    try:
        factory = get_session_factory()

        with factory() as session:
            get_revision(session)

    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Database is not ready",
        ) from exc

    return {"status": "ready"}


# --------------------------------------------------
# In-memory analytics endpoint
# --------------------------------------------------


@app.post(
    "/v1/analytics",
    dependencies=[
        Depends(require_analytics),
    ],
)
def analyze_telemetry(
    payload: AnalyticsRequest,
) -> dict:

    records = [item.to_record() for item in payload.records]

    metrics = MetricsCollector().collect(records)

    analytics = AdvancedAnalytics().analyze(records)

    return {
        "metrics": asdict(metrics),
        "latency_percentiles": (analytics.latency_percentiles),
        "service_summary": (analytics.service_summary.to_dict(orient="records")),
        "error_frequency": (analytics.error_frequency.to_dict(orient="records")),
    }


# --------------------------------------------------
# Direct telemetry ingestion
# --------------------------------------------------


@app.post(
    "/v1/telemetry",
    dependencies=[
        Depends(require_ingestion),
    ],
)
def ingest_telemetry(
    payload: TelemetryBatch,
) -> dict:

    try:
        factory = get_session_factory()

        with factory.begin() as session:
            inserted = insert_events(
                session,
                payload.records,
            )

        record_ingestion(
            source="direct",
            received=len(payload.records),
            inserted=inserted,
        )

    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Telemetry storage unavailable",
        ) from exc

    return {
        "received": len(payload.records),
        "inserted": inserted,
        "duplicates": (len(payload.records) - inserted),
    }


# --------------------------------------------------
# Telemetry summary
# --------------------------------------------------


@app.get(
    "/v1/telemetry/summary",
    dependencies=[
        Depends(require_analytics),
    ],
)
def telemetry_summary(
    response: Response,
    service: str | None = Query(
        default=None,
        min_length=1,
        max_length=100,
    ),
) -> dict:

    try:
        tracer = trace.get_tracer(__name__)

        with tracer.start_as_current_span(
            "telemetry.summary",
        ) as span:
            summary, cache_status = cached_summary(service)

            span.set_attribute(
                "cloudops.cache.status",
                cache_status,
            )

        record_cache_lookup(cache_status)

        response.headers["X-Cache"] = cache_status

        return summary

    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Telemetry storage unavailable",
        ) from exc


# --------------------------------------------------
# Kafka telemetry publishing
# --------------------------------------------------


@app.post(
    "/v1/telemetry/publish",
    status_code=202,
    dependencies=[
        Depends(require_ingestion),
    ],
)
def publish_telemetry(
    payload: TelemetryBatch,
) -> dict:

    messages = (
        (
            event.service,
            event.model_dump_json(),
        )
        for event in payload.records
    )

    try:
        tracer = trace.get_tracer(__name__)

        with tracer.start_as_current_span(
            "kafka.publish",
            kind=SpanKind.PRODUCER,
        ) as span:
            span.set_attribute(
                "messaging.system",
                "kafka",
            )

            span.set_attribute(
                "messaging.destination.name",
                TELEMETRY_TOPIC,
            )

            delivered = publish_messages(
                TELEMETRY_TOPIC,
                messages,
            )

            span.set_attribute(
                "cloudops.messages.delivered",
                delivered,
            )

        KAFKA_PUBLISHED.inc(delivered)

    except (
        KafkaException,
        BufferError,
        RuntimeError,
    ) as exc:
        raise HTTPException(
            status_code=503,
            detail="Kafka publication was not fully confirmed",
        ) from exc

    return {
        "received": len(payload.records),
        "published": delivered,
        "topic": TELEMETRY_TOPIC,
    }


# --------------------------------------------------
# Submit analytics jobs
# --------------------------------------------------


@app.post(
    "/v1/jobs/summary",
    status_code=202,
)
def submit_summary_job(
    payload: SummaryJobRequest,
    principal: AnalyticsPrincipal,
) -> dict:

    try:
        factory = get_session_factory()

        with factory.begin() as session:
            job_id = create_job(
                session,
                owner=principal.name,
                service=payload.service,
            )

    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Job submission unavailable",
        ) from exc

    return {
        "job_id": str(job_id),
        "status": "queued",
    }


# --------------------------------------------------
# Retrieve jobs owned by authenticated principal
# --------------------------------------------------


@app.get("/v1/jobs/{job_id}")
def job_status(
    job_id: UUID,
    principal: AnalyticsPrincipal,
) -> dict:

    try:
        factory = get_session_factory()

        with factory() as session:
            job = get_job(
                session,
                job_id,
                owner=principal.name,
            )

    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Job storage unavailable",
        ) from exc

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    return job


# --------------------------------------------------
# Prometheus and OpenTelemetry
# --------------------------------------------------

configure_api(app)
